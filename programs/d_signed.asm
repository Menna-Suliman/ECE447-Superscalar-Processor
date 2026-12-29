.reg R1 0x80000000
.reg R2 0x7fffffff
BLT R1 R2 next
HALT
next: BLE R2 R2 ok
HALT
ok: SUB R3 R1 R2
HALT
