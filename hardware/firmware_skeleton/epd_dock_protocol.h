#ifndef EPD_DOCK_PROTOCOL_H
#define EPD_DOCK_PROTOCOL_H

#include <stdint.h>
#include <stddef.h>

/*
 * Shared COBS + CRC16 framed binary protocol over USBFS CDC-ACM
 * (CH32V208/CH32V317 USBFS Host <-> ESP32-C6 USB Serial/JTAG 303A:1001, ~800 KB/s).
 * Frame before COBS: [CH:1][LEN:2 LE][SEQ:1][PAYLOAD:LEN][CRC16_LE:2]
 * Delimiter on wire: 0x00
 */

#define PROTO_CH_POWER   0x01u  /* VBUS_mV, I_mA(signed), P_mW, VBAT_mV, SOC%, LM_ST, OTG_ON */
#define PROTO_CH_SENSORS 0x02u  /* sensor_present_mask + TLV blocks (SPA06/SGP41/STCC4/SHT40/VL53L5CX/LD2410C/AS312) */
#define PROTO_CH_INPUT   0x03u  /* key_mask_20b, joy_x_i16, joy_y_i16, joy_z_i16, jog_state */
#define PROTO_CH_AUDIO   0x04u  /* recorder cmd/state/peak_dB/file_id */
#define PROTO_CH_FILE    0x05u  /* TF card READ/WRITE/LIST/ACK chunked bulk transfer */
#define PROTO_CH_CTRL    0x06u  /* CW/WW PWM, RGB mode/brightness, PC mux, OTG policy */

/* Sensor presence bitmask for dock_v4 (missing/unpopulated sensors are cleanly skipped) */
#define SENS_BIT_SPA06    (1u << 0)  /* 0x77 barometric pressure */
#define SENS_BIT_SGP41    (1u << 1)  /* 0x59 VOC + NOx */
#define SENS_BIT_STCC4    (1u << 2)  /* 0x65 true CO2 (ADDR=VCC_3V3) */
#define SENS_BIT_SHT40    (1u << 3)  /* 0x44 T/RH compensation */
#define SENS_BIT_VL53L5CX (1u << 4)  /* 0x29 8x8 ToF + gesture */
#define SENS_BIT_LD2410C  (1u << 5)  /* UART 256000 24G presence */
#define SENS_BIT_AS312    (1u << 6)  /* GPIO PIR wake */
#define SENS_BIT_INA226   (1u << 7)  /* 0x40 power monitor */
#define SENS_BIT_CW2217   (1u << 8)  /* 0x64 battery fuel gauge */
#define SENS_BIT_SY6970   (1u << 9)  /* 0x6A NVDC/OTG charger */

typedef struct __attribute__((packed)) {
    uint16_t vbus_badge_mv;
    int16_t  ibus_badge_ma;
    uint16_t pbus_badge_mw;
    uint16_t vbat_mv;
    uint8_t  soc_pct;
    uint8_t  flags; /* bit0=LM_ST(ext), bit1=OTG_ON, bit2=PC_MUX, bit3=CHARGING */
} epd_power_pkt_t;

typedef struct __attribute__((packed)) {
    uint32_t key_mask;  /* 20 bits: K1..K12 (T9), K13..14 (A/B), K15..16 (SEL/STR), K17..20 (M1..M4) */
    int16_t  joy_x;     /* MLX90393 calibrated X (hard-iron offset subtracted at boot) */
    int16_t  joy_y;     /* MLX90393 calibrated Y */
    int16_t  joy_z;     /* MLX90393 calibrated Z */
    uint8_t  jog;       /* bit0=UP, bit1=DN, bit2=PUSH */
    uint8_t  reserved;
} epd_input_pkt_t;

static inline uint16_t proto_crc16_ccitt(const uint8_t *data, size_t len) {
    uint16_t crc = 0xFFFFu;
    for (size_t i = 0; i < len; i++) {
        crc ^= (uint16_t)data[i] << 8;
        for (uint8_t b = 0; b < 8; b++) {
            crc = (crc & 0x8000u) ? (uint16_t)((crc << 1) ^ 0x1021u) : (uint16_t)(crc << 1);
        }
    }
    return crc;
}

static inline size_t proto_cobs_encode(const uint8_t *in, size_t len, uint8_t *out) {
    size_t read_idx = 0, write_idx = 1, code_idx = 0;
    uint8_t code = 1;
    while (read_idx < len) {
        if (in[read_idx] == 0) {
            out[code_idx] = code;
            code = 1;
            code_idx = write_idx++;
            read_idx++;
        } else {
            out[write_idx++] = in[read_idx++];
            if (++code == 0xFFu) {
                out[code_idx] = code;
                code = 1;
                code_idx = write_idx++;
            }
        }
    }
    out[code_idx] = code;
    out[write_idx++] = 0x00u; /* frame delimiter */
    return write_idx;
}

#endif /* EPD_DOCK_PROTOCOL_H */
