#!/system/bin/sh
f="$1"
while IFS= read -r line || [ -n "$line" ]; do
  i=0; n=${#line}
  while [ $i -lt $n ]; do
    c="${line:$i:1}"
    if [ "$c" = " " ]; then input keyevent 62
    else input text "$c"
    fi
    i=$((i+1))
  done
  input keyevent 66
done < "$f"
