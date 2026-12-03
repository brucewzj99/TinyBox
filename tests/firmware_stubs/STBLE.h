#pragma once
#include <stdint.h>
#include <string>
typedef int tBleStatus;
const int BLE_STATUS_SUCCESS = 0, AD_TYPE_COMPLETE_LOCAL_NAME = 9, ADV_IND = 0;
const int STATIC_RANDOM_ADDR = 0, NO_WHITE_LIST_USE = 0, BNRG_SPI_EXTI_PIN = 0;
static std::string sentCommand;
inline void HCI_Process() {}
inline void hci_le_set_scan_resp_data(int, void *) {}
inline int aci_gap_set_discoverable(int, int, int, int, int, size_t, char *, int, void *, int, int) { return 0; }
inline bool lib_aci_send_data(int, uint8_t *value, size_t) { sentCommand = reinterpret_cast<char *>(value); return true; }
inline void BLEsetup() {}
