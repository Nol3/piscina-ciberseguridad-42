/*
 * Reverse me i'm famous! — level 1 (representation en C del binario)
 *
 * El binario original es un ELF 32-bit PIE i386. Su main:
 *   - imprime "Please enter key: "
 *   - lee una palabra con scanf("%s", value)
 *   - strcmp(value, "__stack_check")
 *   - si coincide: "Good job."; si no: "Nope."
 *
 * Esta es la lógica equivalente, sin la ofuscación del compilador.
 * Se compila con: gcc -o level1 source.c
 */

#include <stdio.h>
#include <string.h>

int main(void)
{
    char value[1024];

    printf("Please enter key: ");
    scanf("%s", value);
    if (strcmp(value, "__stack_check") == 0)
        printf("Good job.\n");
    else
        printf("Nope.\n");
    return 0;
}
