import json
import random
import itertools
import networkx as nx
from collections import defaultdict

# ---------------- KONFIGURACIJA ----------------
NUM_STARTS = 10  # Broj pokretanja planarization algoritma (preporučeno: 5-15)

random.seed(42)


# ---------------- GEOMETRIJA ----------------

def ccw(A, B, C):
    ax, ay = float(A[0]), float(A[1])
    bx, by = float(B[0]), float(B[1])
    cx, cy = float(C[0]), float(C[1])
    return (cy - ay) * (bx - ax) > (by - ay) * (cx - ax)


def segments_intersect_strict(A, B, C, D):
    # Usporedba točaka
    def points_equal(P1, P2):
        return abs(P1[0] - P2[0]) < 1e-9 and abs(P1[1] - P2[1]) < 1e-9

    if points_equal(A, C) or points_equal(A, D) or points_equal(B, C) or points_equal(B, D):
        return False
    return (ccw(A, C, D) != ccw(B, C, D)) and (ccw(A, B, C) != ccw(A, B, D))


def segment_intersection_point(A, B, C, D):
    x1, y1 = float(A[0]), float(A[1])
    x2, y2 = float(B[0]), float(B[1])
    x3, y3 = float(C[0]), float(C[1])
    x4, y4 = float(D[0]), float(D[1])

    denom = (x1 - x2) * (y3 - y4) - (y1 - y2) * (x3 - x4)
    if abs(denom) < 1e-12:
        return None

    px = ((x1 * y2 - y1 * x2) * (x3 - x4) - (x1 - x2) * (x3 * y4 - y3 * x4)) / denom
    py = ((x1 * y2 - y1 * x2) * (y3 - y4) - (y1 - y2) * (x3 * y4 - y3 * x4)) / denom

    def within(p, Q, R):
        x, y = p
        xq, yq = float(Q[0]), float(Q[1])
        xr, yr = float(R[0]), float(R[1])
        return (min(xq, xr) - 1e-8 <= x <= max(xq, xr) + 1e-8 and
                min(yq, yr) - 1e-8 <= y <= max(yq, yr) + 1e-8)

    def points_equal(p, Q):
        return abs(p[0] - float(Q[0])) < 1e-9 and abs(p[1] - float(Q[1])) < 1e-9

    p = (px, py)
    if within(p, A, B) and within(p, C, D):
        if points_equal(p, A) or points_equal(p, B) or points_equal(p, C) or points_equal(p, D):
            return None
        return p
    return None


# ---------------- BROJANJE PRESJEKA ----------------

def count_crossings_and_points(G, pos):
    edges = list(G.edges())
    crossings = 0
    points = []

    for (u, v), (a, b) in itertools.combinations(edges, 2):
        A, B = pos[u], pos[v]
        C, D = pos[a], pos[b]

        if segments_intersect_strict(A, B, C, D):
            crossings += 1
            p = segment_intersection_point(A, B, C, D)
            if p is not None:
                points.append(p)

    return crossings, points


def count_edge_crossings(edge, G_planar, pos):
    """Broji koliko puta novi brid siječe postojeći planarni graf"""
    u, v = edge
    A, B = pos[u], pos[v]
    crossings = 0

    for a, b in G_planar.edges():
        C, D = pos[a], pos[b]
        if segments_intersect_strict(A, B, C, D):
            crossings += 1

    return crossings


# ---------------- PLANARIZATION HEURISTIC ----------------

def find_maximal_planar_subgraph(G):
    """
    Nalazi maksimalni planarni podgraf.
    Dodaje bridove jedan po jedan dok graf ostaje planaran.
    """
    G_planar = nx.Graph()
    G_planar.add_nodes_from(G.nodes())

    # Sortiraj bridove po stupnju vrhova (heuristika)
    edges = list(G.edges())
    edges.sort(key=lambda e: G.degree(e[0]) + G.degree(e[1]), reverse=True)

    for u, v in edges:
        G_planar.add_edge(u, v)
        is_planar, _ = nx.check_planarity(G_planar)

        if not is_planar:
            G_planar.remove_edge(u, v)

    return G_planar


def planarization_layout(G):
    # Nađi maksimalni planarni podgraf
    G_planar = find_maximal_planar_subgraph(G)

    # Nacrtaj planarni dio
    if len(G_planar.edges()) > 0:
        is_planar, embedding = nx.check_planarity(G_planar)
        if is_planar:
            pos = nx.planar_layout(G_planar)
        else:
            pos = nx.spring_layout(G_planar, seed=42)
    else:
        pos = nx.spring_layout(G, seed=42)

    # Dodaj random pozicije vrhovima koji nemaju pozicije
    for node in G.nodes():
        if node not in pos:
            pos[node] = (random.random(), random.random())

    return pos, G_planar


def edge_insertion_optimization(G, pos, G_planar, removed_edges, iterations=100):

    pos = dict(pos)  # kopija pozicija

    for (u, v) in removed_edges:
        # trenutno najbolji broj presijecanja za ovaj brid
        best_cross = count_edge_crossings((u, v), G_planar, pos)
        best_pos = dict(pos)

        for _ in range(iterations):
            # zapamti stare pozicije
            old_u = pos[u]
            old_v = pos[v]

            # mali slučajni pomaci
            dx = random.uniform(-0.1, 0.1)
            dy = random.uniform(-0.1, 0.1)

            pos[u] = (old_u[0] + dx, old_u[1] + dy)
            pos[v] = (old_v[0] - dx, old_v[1] - dy)

            new_cross = count_edge_crossings((u, v), G_planar, pos)

            if new_cross < best_cross:
                best_cross = new_cross
                best_pos = dict(pos)
            else:
                # vrati stare pozicije
                pos[u] = old_u
                pos[v] = old_v

        # prihvati najbolju verziju i "zaključa" brid
        pos = dict(best_pos)
        G_planar.add_edge(u, v)

    return pos



def planarization_heuristic(G, optimize=True):
    # Nađi planarni podgraf i nacrtaj ga
    pos, G_planar = planarization_layout(G)

    # Pronađi uklonjene bridove
    removed_edges = []
    for u, v in G.edges():
        if not G_planar.has_edge(u, v):
            removed_edges.append((u, v))

    # Ako je tražena optimizacija, pokušaj smanjiti križanja
    if optimize and removed_edges:
        # Sortiraj uklonjene bridove po potencijalnim križanjima
        removed_edges.sort(key=lambda e: count_edge_crossings(e, G_planar, pos))
        pos = edge_insertion_optimization(G, pos, G_planar, removed_edges) #ovjde imamo najbolje pozicije

    # Konačno brojanje
    crossings, points = count_crossings_and_points(G, pos)
    # Vraćanje rezultata
    return crossings, pos, points


# ---------------- MULTI-START PLANARIZATION ----------------

def multi_start_planarization(G, num_starts=5):
    """
    Pokreće planarization heuristiku više puta s različitim random seedovima
    i vraća najbolje rješenje.
    """
    best_crossings = float('inf')
    best_pos = None
    best_points = []

    original_seed = random.getstate()

    for i in range(num_starts):
        random.seed(42 + i)
        crossings, pos, points = planarization_heuristic(G, optimize=True)

        if crossings < best_crossings:
            best_crossings = crossings
            best_pos = pos
            best_points = points

        if best_crossings == 0:
            break

    random.setstate(original_seed)

    return best_crossings, best_pos, best_points


# ---------------- JSON → GRAF ----------------

def graph_from_json(data):
    # Pretvori JSON podatke u NetworkX graf
    G = nx.Graph()
    for u, neigh in data["graph"].items():
        for v in neigh:
            G.add_edge(int(u), int(v))
    return G


# ---------------- GLAVNA ANALIZA ----------------

def analyze_graph_from_json(data):
    """
    Analizira graf i računa križni broj koristeći planarization heuristic.

    Args:
        data: JSON podaci s grafom

    Returns:
        Dictionary s rezultatima analize
    """
    G = graph_from_json(data)

    # Provjeri planarost s gotovom funkcijom
    planar, _ = nx.check_planarity(G)

    # Pripremi rezultat
    result = {
        "planar": planar,
        "crossing_number": 0,
        "positions": {},
        "crossings": [],
        "method": "planarization_heuristic"
    }
    # ako je planaran, vrati da je planaran i ostalo prazno
    if planar:
        pos = nx.planar_layout(G)
        crossings = 0
        points = []
    else:
        # Koristi planarization heuristic
        crossings, pos, points = multi_start_planarization(G, num_starts=NUM_STARTS)

        result["crossing_number"] = crossings
        result["crossings"] = [{"x": float(x), "y": float(y)} for x, y in points]

    for v, (x, y) in pos.items():
        result["positions"][str(v)] = {"x": float(x), "y": float(y)}

    return result


# ---------------- PRIMJER POZIVA ----------------

if __name__ == "__main__":
    # Primjer 1: K5 (potpuni graf na 5 vrhova) - crossing number = 1
    print("=== Test 1: K5 (očekivani crossing number: 1) ===")
    input_data_k5 = {
        "graph": {
            "0": [1, 2, 3, 4],
            "1": [0, 2, 3, 4],
            "2": [0, 1, 3, 4],
            "3": [0, 1, 2, 4],
            "4": [0, 1, 2, 3]
        }
    }

    output_k5 = analyze_graph_from_json(input_data_k5)
    print(json.dumps(output_k5, indent=2))
    print()

    # Primjer 2: K3,3 (potpuni bipartitni graf) - crossing number = 1
    print("=== Test 2: K3,3 (očekivani crossing number: 1) ===")
    input_data_k33 = {
        "graph": {
            "0": [3, 4, 5],
            "1": [3, 4, 5],
            "2": [3, 4, 5],
            "3": [0, 1, 2],
            "4": [0, 1, 2],
            "5": [0, 1, 2]
        }
    }

    output_k33 = analyze_graph_from_json(input_data_k33)
    print(json.dumps(output_k33, indent=2))
    print()

    # Primjer 3: Petersen graf - crossing number = 2
    print("=== Test 3: Petersen graf (očekivani crossing number: 2) ===")
    input_data_petersen = {
        "graph": {
            "0": [1, 4, 5],
            "1": [0, 2, 6],
            "2": [1, 3, 7],
            "3": [2, 4, 8],
            "4": [0, 3, 9],
            "5": [0, 7, 8],
            "6": [1, 8, 9],
            "7": [2, 5, 9],
            "8": [3, 5, 6],
            "9": [4, 6, 7]
        }
    }

    output_petersen = analyze_graph_from_json(input_data_petersen)
    print(json.dumps(output_petersen, indent=2))