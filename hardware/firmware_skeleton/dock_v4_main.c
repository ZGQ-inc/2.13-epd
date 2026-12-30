/*
 * dock_v4_main.c — Skeleton firmware logic for CH32V208RBT6 Smart Sensor Dock
 * Option Byte requirement: SRAM_CODE_MODE = 1xx (160KB Flash / 32KB SRAM) to fit VL53L5CX ~86KB blob.
 * Pin mapping: see 2.13epd/hardware/dock_v4/PINMAP_AND_BOM.md
 */
#include <stdint.h>
#include "epd_dock_protocol.h"

#define I2C_ADDR_VL53L5CX  0x29u
#define I2C_ADDR_INA226    0x40u
#define I2C_ADDR_SHT40     0x44u
#define I2C_ADDR_SGP41     0x59u
#define I2C_ADDR_CW2217    0x64u
#define I2C_ADDR_STCC4     0x65u  /* ADDR tied to VCC_3V3 to avoid CW2217 @ 0x64 */
#define I2C_ADDR_SY6970    0x6Au
#define I2C_ADDR_SPA06     0x77u

/* Platform hooks (implement using WCH EVT ch32v20x_i2c / usbfs_host / usart) */
extern int  i2c2_probe(uint8_t addr7);
extern void gpio_set_radar_power(int on);
extern void gpio_set_tof_power(int on);
extern void gpio_set_usb_mux_pc(int pc_passthrough);
extern void gpio_set_otg_en(int on);
extern int  gpio_read_ext_vbus_present(void);
extern int  gpio_read_pir(void);
extern int  gpio_read_radar_out(void);
extern void usb_host_send_frame(uint8_t ch, const uint8_t *payload, uint16_t len);
extern void vl53l5cx_upload_fw_and_init(void);
extern void stcc4_feed_sht40_rh_t(int32_t temp_mc, uint32_t rh_mpct);

static uint32_t g_sensor_mask = 0;

uint32_t dock_probe_sensors(void) {
    uint32_t m = 0;
    if (i2c2_probe(I2C_ADDR_INA226))   m |= SENS_BIT_INA226;
    if (i2c2_probe(I2C_ADDR_CW2217))   m |= SENS_BIT_CW2217;
    if (i2c2_probe(I2C_ADDR_SY6970))   m |= SENS_BIT_SY6970;
    if (i2c2_probe(I2C_ADDR_SPA06))    m |= SENS_BIT_SPA06;
    if (i2c2_probe(I2C_ADDR_SGP41))    m |= SENS_BIT_SGP41;
    if (i2c2_probe(I2C_ADDR_STCC4))    m |= SENS_BIT_STCC4;
    if (i2c2_probe(I2C_ADDR_SHT40))    m |= SENS_BIT_SHT40;
    if (i2c2_probe(I2C_ADDR_VL53L5CX)) m |= SENS_BIT_VL53L5CX;
    /* LD2410C-P (UART2 256000) & AS312 (GPIO PA1) probed via response/debounce */
    g_sensor_mask = m;
    return m;
}

/*
 * Safe bidirectional power policy ("哪边有电用哪边"):
 * - Never assert OTG_EN when external VBUS is present (LM66200 already passes external 5V).
 * - Only assert OTG_EN when badge is docked and dock battery SOC > 10%.
 * - Note: do NOT assert DTR/RTS on ESP32-C6 USB Serial/JTAG (303A:1001) after enumeration.
 */
void dock_power_policy_tick(uint8_t dock_soc_pct, int pc_passthrough_btn) {
    int ext_vbus = gpio_read_ext_vbus_present();
    gpio_set_usb_mux_pc(pc_passthrough_btn ? 1 : 0);
    if (ext_vbus) {
        gpio_set_otg_en(0);
    } else if (dock_soc_pct > 10u) {
        gpio_set_otg_en(1);
    } else {
        gpio_set_otg_en(0);
    }
}

/* Power-gated presence fusion: AS312 PIR wakes LD2410C-P & VL53L5CX on demand */
void dock_presence_fusion_tick(uint32_t now_ms, uint32_t *last_activity_ms) {
    if (gpio_read_pir() || gpio_read_radar_out()) {
        *last_activity_ms = now_ms;
        gpio_set_radar_power(1);
        if (g_sensor_mask & SENS_BIT_VL53L5CX) gpio_set_tof_power(1);
    } else if ((now_ms - *last_activity_ms) > 30000u) {
        gpio_set_radar_power(0);
        gpio_set_tof_power(0);
    }
}
