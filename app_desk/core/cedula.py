import re
CEDULA_RE = re.compile(r"^[0-9]{10}$")

def validar_cedula(cedula: str) -> bool:
    if not CEDULA_RE.match(cedula):
        return False
    prov = int(cedula[:2])
    if prov < 1 or prov > 24:
        return False
    digits = list(map(int, cedula))
    suma = 0
    for i in range(9):
        num = digits[i]
        if i % 2 == 0:
            num *= 2
            if num > 9:
                num -= 9
        suma += num
    check = 10 - (suma % 10)
    if check == 10:
        check = 0
    return check == digits[9]
