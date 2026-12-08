y=$1; a=$2; b=$3; f=${KAG_PDFS:-pdfs}/KAG_Report_$y.pdf; d=./full/$y; mkdir -p $d; w=$(mktemp -d)
for i in $(seq $a $b); do [ -s $d/$i.txt ] && continue; pdftoppm -r 300 -gray -f $i -l $i $f $w/p >/dev/null 2>&1; img=$(ls $w/p*.pgm 2>/dev/null|head -1); [ -z "$img" ] && continue; tesseract $img $d/$i --psm 6 >/dev/null 2>&1; rm -f $w/p*.pgm; done
