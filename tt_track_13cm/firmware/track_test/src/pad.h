// UGOKU Pad(スマートフォンのアプリ)と BLE でつなぐ
#pragma once
void padBegin();
bool padConnected();
int padValue(int channel);   // 最後に届いた値 0-255。つないでからまだ届いていなければ -1
