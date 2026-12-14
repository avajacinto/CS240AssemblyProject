; Example 3: Spider-sense countdown
    LDI R0, 3
    LDI R1, -1
    LDI R2, 0

countdown:
    OUT 1, R0
    ADD R0, R0, R1
    CMP R0, R2
    JZ finished
    JMP countdown

finished:
    HALT

