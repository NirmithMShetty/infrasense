y=$1; f=${KAG_PDFS:-pdfs}/KAG_Report_$y.pdf; d=./full3/$y; mkdir -p $d; w=$(mktemp -d)
for i in $(cat /tmp/pages3_$y.txt); do [ -s $d/$i.txt ] && continue; pdftoppm -r 400 -gray -f $i -l $i $f $w/p >/dev/null 2>&1; img=$(ls $w/p*.pgm|head -1); python3 ./clean.py $img $w/c.png; tesseract $w/c.png $d/$i --psm 6 >/dev/null 2>&1; rm -f $w/p*.pgm $w/c.png; done
