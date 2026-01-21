# Graph Planarization & Crossing Number

Python implementacija heuristike za procjenu crossing number-a grafa
korištenjem planarization pristupa.

## Zahtjevi
- Python 3.9+
- networkx

## Instalacija
pip install -r requirements.txt

## Pokretanje
python planarization.py

## Ulaz
Graf se zadaje u JSON formatu:
{
  "graph": {
    "0": [1,2],
    "1": [0,2],
    "2": [0,1]
  }
}

## Izlaz
- planarnost grafa
- procijenjeni crossing number
- pozicije vrhova
- točke presijecanja
