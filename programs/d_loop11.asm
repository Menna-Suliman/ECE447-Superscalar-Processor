# Loop that counts down from 5 and adds 4 each time
# Expected: R1 = -1, R2 = 24
ADDI R1 Z 5
loop: ADDI R2 R2 4
ADDI R1 R1 -1
BGEZ R1 loop
HALT
