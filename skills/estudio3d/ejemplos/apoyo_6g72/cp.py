import sys; sys.path[:0]=['.','../scripts']
import culata_6g72 as c, tren_6g72 as t
c.ASOMA=float(sys.argv[4]); c.CONICIDAD=float(sys.argv[1]); c.CUMBRERA=float(sys.argv[2]); t.REBAJE_RECTO=float(sys.argv[3]); print(sys.argv[1:],[round(v,2) for v in t.compresion()], c.radio_base(-1),c.radio_base(1))
