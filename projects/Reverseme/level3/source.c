/*
 * Reverse me i'm famous! — level 3 (representación en C del binario)
 *
 * Binario original: ELF 64-bit PIE, x86-64. La lógica real, tras quitar las
 * funciones señuelo (nice/try/but/this/it/not/that/easy, que solo imprimen
 * palabras y nunca se llaman):
 *
 *   1. scanf("%23s", value): como mucho 23 caracteres.
 *   2. exige value[0] == '4' y value[1] == '2' (los dos primeros bytes).
 *   3. result[0] = '*'; después, en bloques de 3 caracteres desde value[2]:
 *          result[a++] = (char)atoi(bloque);
 *      hasta que result["..."] tenga 8 caracteres.
 *   4. strcmp(result, "********") == 0 -> "Good job."; si no, "Nope."
 *
 * Solución: "42" + 7 bloques que conviertan a 42 ('*'). El más obvio es
 * "042" (atoi("042") == 42). Queda:
 *      42 042 042 042 042 042 042 042
 *      "42042042042042042042042"   (23 caracteres)
 */

#include <stdio.h>
#include <stdlib.h>
#include <string.h>

static void no(void)
{
    printf("Nope.\n");
    exit(1);
}

int main(void)
{
    char value[32] = {0};
    char result[16];
    char block[4] = {0};
    size_t i;
    int a;

    printf("Please enter key: ");
    if (scanf("%23s", value) != 1)
    {
        no();
        return (0);
    }
    if (value[0] != '4' || value[1] != '2')
    {
        no();
        return (0);
    }

    memset(result, 0, sizeof(result));
    result[0] = '*';
    a = 1;
    i = 2;
    while (strlen(result) < 8 && i < strlen(value))
    {
        block[0] = value[i];
        block[1] = value[i + 1];
        block[2] = value[i + 2];
        block[3] = '\0';
        result[a++] = (char)atoi(block);
        i += 3;
    }
    result[a] = '\0';

    if (strcmp(result, "********") == 0)
        printf("Good job.\n");
    else
        no();
    return (0);
}
