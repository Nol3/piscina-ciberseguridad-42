#!/bin/bash
# Stockholm — demo segura de 30 s (pensada para ejecutarse DENTRO del contenedor).
# Comprueba que ~/infection es un directorio normal antes de cifrar nada.

set -u
cd "$(dirname "$0")/.." || exit 1

if [ -z "${HOME:-}" ] || [ ! -d "$HOME" ]; then
    echo "demo: HOME no definido"; exit 1
fi

INF="$HOME/infection"
if [ "$(basename "$INF")" != "infection" ] || [ "$HOME" = "/" ]; then
    echo "demo: HOME raro ($HOME); mejor ejecuta esto en el contenedor"; exit 1
fi

rm -rf "$INF"
mkdir -p "$INF/docs"
printf 'informe trimestral\n'  > "$INF/informe.pdf"
printf 'notas de reunion\n'    > "$INF/notas.txt"
printf 'hoja de calculo\n'     > "$INF/docs/ventas.xlsx"
printf 'no me toques\n'        > "$INF/readme.md"
head -c 4000 /dev/urandom      > "$INF/foto.jpg"

KEY='ClaveDeDemoDe16+'

echo "== antes =="
find "$INF" -type f | sort | sed "s|$HOME|~|g"

echo; echo "== ./stockholm \$KEY =="
./stockholm "$KEY"
echo; echo "-- ficheros ahora:"
find "$INF" -type f | sort | sed "s|$HOME|~|g"
echo "-- readme.md (extension no afectada):"
cat "$INF/readme.md"

echo; echo "== ./stockholm -r \$KEY =="
./stockholm -r "$KEY"
echo; echo "-- restaurado:"
find "$INF" -type f | sort | sed "s|$HOME|~|g"
cat "$INF/informe.pdf"

echo; echo "== clave mala: los .ft quedan intactos =="
./stockholm "$KEY" >/dev/null
./stockholm -r "OtraClaveDe16Car+" ; echo "exit=$?"
ls "$INF" | sort | sed "s|$HOME|~|g"
./stockholm -r "$KEY" >/dev/null

echo; echo "demo OK"
