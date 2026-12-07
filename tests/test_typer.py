from importer.typer import classify


def test_classify():
    assert classify("Sommerstevnet i Sarons Dal") == ["Stevne"]
    assert classify("Adventsmøte i Os") == ["Møte"]
    assert classify("Barne- og ungdomsleir") == ["Leir", "Barn og unge"]
    assert classify("Nyttårsretreat") == ["Retreat"]
    assert classify("Julegudsteneste") == ["Gudstjeneste"]
    assert classify("Misjonssalen Sandnes", fixed=["Møte"]) == ["Møte"]
    assert classify("Mann27") == ["Annet"]
    assert classify("Grønland rundt", "Reise") == ["Reise"]
