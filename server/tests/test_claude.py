"""Il contatore dei post-it che arrivano a pezzi."""
from app.claude import Contatore


def test_conta_i_post_it_finiti():
    c = Contatore()
    assert c.aggiungi('{"gruppi":[{"postit":[{"titolo":"A","fonti":[]},') == 1
    assert c.aggiungi('{"titolo":"B","fonti":[]}]}]}') == 2


def test_la_marca_spezzata_tra_due_pezzi_si_conta_una_volta():
    c = Contatore()
    assert c.aggiungi('"titolo":"A","fon') == 0
    assert c.aggiungi('ti":[],"x":1,"fonti":[]') == 2


def test_quella_gia_contata_non_si_conta_di_nuovo():
    c = Contatore()
    c.aggiungi('"fonti":')
    assert c.aggiungi('[],') == 1
    assert c.aggiungi('') == 1


def test_anche_un_carattere_alla_volta():
    c = Contatore()
    for ch in 'x"fonti":y"fonti":z': c.aggiungi(ch)
    assert c.visti == 2
