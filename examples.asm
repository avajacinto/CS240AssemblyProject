; WEB-16 example programs

; Run each section separately because HALT stops the simulator.

; Example 1: web-shooter greeting
greeting:
    LDI R0, 87
    OUT 0, R0
    LDI R0, 69
    OUT 0, R0
    LDI R0, 66
    OUT 0, R0
    LDI R0, 33
    OUT 0, R0
    LDI R0, 10
    OUT 0, R0
    HALT

