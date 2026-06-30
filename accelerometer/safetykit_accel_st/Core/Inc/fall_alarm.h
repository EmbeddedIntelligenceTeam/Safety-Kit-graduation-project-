/*
 * fall_alarm.h
 *
 * Fall Detection Safety Kit - Alarm Module
 * Uses LD1 (PI1) on STM32F746G-DISCO
 */

#ifndef INC_FALL_ALARM_H_
#define INC_FALL_ALARM_H_

#include "stm32f7xx_hal.h"

/* Fall Detection States */
typedef enum {
    STATE_NORMAL = 0,   /* LED OFF */
    STATE_FALL   = 1    /* LED BLINK for ALARM_DURATION */
} FallState_t;

/* Configuration */
#define FALL_CLASS_ID       1
#define ALARM_DURATION_MS   5000   /* LED blinks for 5 seconds after fall */

/* LD1 on STM32F746G-DISCO = PI1 */
#define LED_LD1_PORT        GPIOI
#define LED_LD1_PIN         GPIO_PIN_1

/* Function prototypes */
void FALL_Init(void);
FallState_t FALL_Evaluate(int32_t classification_result);
void FALL_UpdateLED(void);

#endif /* INC_FALL_ALARM_H_ */
