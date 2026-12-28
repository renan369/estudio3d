# rehace el proyecto móvil en pa a partir del guardado: hazlo.sh (los STL ya están en stla)
W=/tmp/claude-0/s/708635598212/scratchpad; cd $W; rm -rf pa; cp -r viejo/antes_movil pa; rm -f pa/design.mesh.txt pa/muelles.stl.txt pa/change.json
P=~/.venv3d/bin/python; $P anima.py pa stla >/dev/null && $P une_asm.py pa && $P elec.py && $P sube.py pa elec.json && $P une_elec.py pa || exit 1
cd stla; for n in *.stl; do rm -f ../pa/$n.txt; done; $W/cad $W/pa --import *.stl 2>&1 | grep ERROR
cd $W; timeout 420 $W/cad $W/pa --picture $W/pa.png > pa.log 2>&1; grep -E "ERROR|WARN|verlap|bodies," pa.log | cut -c1-600
