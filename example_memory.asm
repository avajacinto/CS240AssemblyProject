; Example 2: store and retrieve a web-impact reading
    LDI R1, 42
    LDI R2, 0x007F
    ST R1, [R2+0]
    LD R3, [R2+0]
    OUT 1, R3
    HALT

