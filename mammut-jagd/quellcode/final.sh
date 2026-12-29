#!/bin/bash
D=../out/final; mkdir -p $D
one(){ for k in 1 2 3; do ../venv/bin/python render.py $1 1600 680 5 ../out/final $2 2 >> ../out/final/$1.log 2>&1 && break; done; }
export -f one; printf '%s\n' "s6 0:72" "s6 72:" "s4 :" "s5 :" "s3 :" "s1 :" "s7 :" "s2 :" | xargs -P 2 -L1 bash -c 'one $0 $1'; echo DONE
