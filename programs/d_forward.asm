# forwarding in the scalar pipeline
# Expected: R5 = 10, R6 = 13, R7 = 130, R8 = 117
ADDI R5 Z 10
ADDI R6 R5 3
MUL R7 R6 R5
SUB R8 R7 R6
HALT
