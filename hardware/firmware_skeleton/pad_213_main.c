/*
 * pad_213_main.c — Skeleton firmware logic for CH32V317WCU6 2.13 Expansion Pad
 * Features:
 * - USBFS Host (PA11/PA12) <-> 2.13 ESP32-C6 (303A:1001) via CH442E (~800 KB/s)
 * - Hysteresis charging (stop 5V OTG after <20mA for 30s; resume when badge <80% — NO LiPo trickle!)
 * - 5x4 NKRO key matrix + MLX90393 (0x0C) hard-iron offset zeroing (isolates 3520BOX magnet)
 * - ES8311 (0x18) + ZTS6216 + NS4150B voice recorder -> 4-bit SDIO TF card
 * - 20x WS2812B-1313-V6 rear frosted LEDs (capped 20-35% default brightness!)
 */
#include <stdint.h>
#include "epd_dock_protocol.h"

#define I2C_ADDR_MLX90393  0x0Cu
#define I2C_ADDR_ES8311    0x18u
#define I2C_ADDR_INA226    0x40u
#define I2C_ADDR_CW2217    0x64u
#define I2C_ADDR_SY6970    0x6Au

#define CHARGE_FULL_MA         20
#define CHARGE_FULL_HOLD_MS    30000u
#define CHARGE_RESUME_SOC_PCT  80u
#define RGB_DEFAULT_MAX_PCT    30u  /* 20x36mA * 30% = ~216mA max white / ~65mA rainbow */

static int16_t g_joy_ox = 0, g_joy_oy = 0, g_joy_oz = 0;
static uint32_t g_low_cur_since_ms = 0;
static int g_otg_active = 0;

extern void gpio_set_otg_en(int on);
extern void gpio_set_rgb_power(int on);
extern void gpio_set_amp_enable(int on);
extern void mlx90393_read_raw(int16_t *x, int16_t *y, int16_t *z);

void pad_joy_calibrate_zero(void) {
    int32_t sx = 0, sy = 0, sz = 0;
    for (int i = 0; i < 16; i++) {
        int16_t x, y, z;
        mlx90393_read_raw(&x, &y, &z);
        sx += x; sy += y; sz += z;
    }
    g_joy_ox = (int16_t)(sx / 16);
    g_joy_oy = (int16_t)(sy / 16);
    g_joy_oz = (int16_t)(sz / 16);
}

void pad_hysteresis_charge_tick(uint32_t now_ms, int ext_vbus, int16_t ibus_ma, uint8_t badge_soc, uint8_t pad_soc) {
    if (ext_vbus) {
        g_otg_active = 0;
        gpio_set_otg_en(0);
        g_low_cur_since_ms = 0;
        return;
    }
    if (pad_soc <= 15u) {
        g_otg_active = 0;
        gpio_set_otg_en(0);
        return;
    }
    if (!g_otg_active && badge_soc < CHARGE_RESUME_SOC_PCT) {
        g_otg_active = 1;
        g_low_cur_since_ms = 0;
        gpio_set_otg_en(1);
    } else if (g_otg_active) {
        if (ibus_ma >= 0 && ibus_ma < CHARGE_FULL_MA) {
            if (g_low_cur_since_ms == 0) g_low_cur_since_ms = now_ms;
            if ((now_ms - g_low_cur_since_ms) >= CHARGE_FULL_HOLD_MS) {
                g_otg_active = 0;
                gpio_set_otg_en(0);
            }
        } else {
            g_low_cur_since_ms = 0;
        }
    }
}
