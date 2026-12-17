/*
 * Reverse me i'm famous! — level 2 (representación en C del binario)
 *
 * Lógica del binario original (ELF 32-bit):
 *   - lee la clave con scanf("%s", value); si falla -> no()
 *   - exige value[0] == '0' y value[1] == '0'      -> si no, no()
 *   - result[0] = 'd' y, en bloques de 3 caracteres desde el índice 2:
 *         atoi(bloque) -> result[a++]
 *     hasta que result tenga 8 caracteres o se acabe la entrada
 *   - strcmp(result, "delabere") -> ok() / no()
 *   - no(): puts("Nope.") + exit(1);  ok(): puts("Good job.") + return
 *
 * Por eso la clave es "00" + 7 grupos de 3 dígitos ASCII:
 *   101='e' 108='l' 097='a' 098='b' 101='e' 114='r' 101='e'
 *   -> "00101108097098101114101"
 */

#include <stdio.h>
#include <stdlib.h>
#include <string.h>

static void no(void)
{
    printf("Nope.\n");
    exit(1);
}

static void ok(void)
{
    printf("Good job.\n");
}

int main(void)
{
    char value[1024] = {0};
    char result[1024];
    int ascii;
    int len;
    int i;
    int a;
    char number[4];

    printf("Please enter key: ");
    if (scanf("%s", value) != 1)
        no();
    len = (int)strlen(value);
    if (value[1] != '0')
        no();
    if (value[0] != '0')
        no();

    memset(result, 0, 9);
    result[0] = 'd';
    a = 1;
    i = 2;
    while ((int)strlen(result) < 8 && i < len)
    {
        strncpy(number, value + i, 3);
        number[3] = '\0';
        ascii = atoi(number);
        result[a++] = (char)ascii;
        i += 3;
    }
    result[a] = '\0';
    if (strcmp(result, "delabere") == 0)
        ok();
    else
        no();
    return (0);
}
