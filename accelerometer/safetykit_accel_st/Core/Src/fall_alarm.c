/*
 * fall_alarm.c
 *
 * Fall Detection Safety Kit - Alarm Module
 */

#include "fall_alarm.h"

static uint32_t alarm_start_tick = 0;
static FallState_t current_state = STATE_NORMAL;

/**
 * @brief  Initializes LD1 (PI1) as GPIO Output for LED alarm.
 */
void FALL_Init(void)
{
    GPIO_InitTypeDef GPIO_InitStruct = {0};
    __HAL_RCC_GPIOI_CLK_ENABLE();
    GPIO_InitStruct.Pin   = LED_LD1_PIN;
    GPIO_InitStruct.Mode  = GPIO_MODE_OUTPUT_PP;
    GPIO_InitStruct.Pull  = GPIO_NOPULL;
    GPIO_InitStruct.Speed = GPIO_SPEED_FREQ_LOW;
    HAL_GPIO_Init(LED_LD1_PORT, &GPIO_InitStruct);
    HAL_GPIO_WritePin(LED_LD1_PORT, LED_LD1_PIN, GPIO_PIN_RESET);
}

/**
 * @brief  Evaluates classification result and triggers alarm if fall detected.
 * @param  classification_result  argmax of DT output (0=ADL, 1=FALL)
 * @retval FallState_t  Current alarm state
 */
FallState_t FALL_Evaluate(int32_t classification_result)
{
    if (classification_result == FALL_CLASS_ID)
    {
        current_state = STATE_FALL;
        alarm_start_tick = HAL_GetTick();
    }
    else if (current_state == STATE_FALL)
    {
        /* Check if alarm duration has elapsed */
        if ((HAL_GetTick() - alarm_start_tick) >= ALARM_DURATION_MS)
        {
            current_state = STATE_NORMAL;
        }
    }
    return current_state;
}

/**
 * @brief  Updates LED based on current alarm state.
 *         NORMAL: LED OFF
 *         FALL:   LED TOGGLE (blink)
 */
void FALL_UpdateLED(void)
{
    if (current_state == STATE_FALL)
    {
        HAL_GPIO_TogglePin(LED_LD1_PORT, LED_LD1_PIN);
    }
    else
    {
        HAL_GPIO_WritePin(LED_LD1_PORT, LED_LD1_PIN, GPIO_PIN_RESET);
    }
}
