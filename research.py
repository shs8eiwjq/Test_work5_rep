import math
import os
import random
import statistics
import subprocess
import sys
import time
import tracemalloc
import structures
from structures import Dynamic_Array, Graph, Min_Heap, INFINITY


def make_array(length, capacity=None):
    arr = Dynamic_Array()
    cap = capacity if capacity is not None else length * 4
    arr.capacity = cap
    arr.destinations = list(range(length)) + [-1] * (cap - length)
    arr.weights = [1] * length + [-1] * (cap - length)
    arr.length = length
    return arr


def print_table(headers, rows):
    widths = [max(len(headers[i]), max(len(r[i]) for r in rows)) for i in range(len(headers))]
    sep = "+-" + "-+-".join("-" * w for w in widths) + "-+"
    print(sep)
    print("| " + " | ".join(headers[i].ljust(widths[i]) for i in range(len(headers))) + " |")
    print(sep)
    for r in rows:
        print("| " + " | ".join(r[i].ljust(widths[i]) for i in range(len(headers))) + " |")
    print(sep)


def table_dynamic_array_methods():
    lengths = [800, 1600, 3200, 6400, 12800, 35600, 71200]
    headers = ["length", "add (новое)", "add замена (последний)", "add замена (первый)", "delete (последний)", "delete (отсутствует)", "delete (первый)", "get_edge", "get_length"]
    rows = []

    for L in lengths:
        arr = make_array(L)

        times = []
        for _ in range(10):
            t0 = time.perf_counter_ns()
            arr.add(L + 10, 5)
            times.append(time.perf_counter_ns() - t0)
            arr.delete(L + 10)
        med_add_new = statistics.median(times) / 1000

        times = []
        last_v = arr.destinations[arr.length - 1]
        for _ in range(10):
            t0 = time.perf_counter_ns()
            arr.add(last_v, 7)
            times.append(time.perf_counter_ns() - t0)
        med_add_last = statistics.median(times) / 1000

        times = []
        first_v = arr.destinations[0]
        for _ in range(10):
            t0 = time.perf_counter_ns()
            arr.add(first_v, 9)
            times.append(time.perf_counter_ns() - t0)
        med_add_first = statistics.median(times) / 1000

        times = []
        last_v = arr.destinations[arr.length - 1]
        for _ in range(10):
            t0 = time.perf_counter_ns()
            arr.delete(last_v)
            times.append(time.perf_counter_ns() - t0)
            arr.add(last_v, 1)
        med_del_last = statistics.median(times) / 1000

        times = []
        for _ in range(10):
            t0 = time.perf_counter_ns()
            arr.delete(L + 99)
            times.append(time.perf_counter_ns() - t0)
        med_del_miss = statistics.median(times) / 1000

        times = []
        for _ in range(10):
            fv = arr.destinations[0]
            t0 = time.perf_counter_ns()
            arr.delete(fv)
            times.append(time.perf_counter_ns() - t0)
            arr.add(fv, 1)
        med_del_first = statistics.median(times) / 1000

        times = []
        for _ in range(10):
            t0 = time.perf_counter_ns()
            arr.get_edge(L // 2)
            times.append(time.perf_counter_ns() - t0)
        med_get_edge = statistics.median(times) / 1000

        times = []
        for _ in range(10):
            t0 = time.perf_counter_ns()
            arr.get_length()
            times.append(time.perf_counter_ns() - t0)
        med_get_len = statistics.median(times) / 1000

        rows.append([str(L), f"{med_add_new:.3f}", f"{med_add_last:.3f}", f"{med_add_first:.3f}", f"{med_del_last:.3f}", f"{med_del_miss:.3f}", f"{med_del_first:.3f}", f"{med_get_edge:.3f}", f"{med_get_len:.3f}"])

    print_table(headers, rows)


def table_dynamic_array_resizes():
    capacities = [1024, 2048, 4096, 8192, 16384, 32768, 65536]
    headers = ["capacity", "array_resize_up (length = capacity), мкс", "array_resize_low (length = capacity/4), мкс", "up, нс на элемент", "low, нс на элемент"]
    rows = []

    for cap in capacities:
        times_up = []
        for _ in range(10):
            arr = make_array(cap, cap)
            t0 = time.perf_counter_ns()
            arr.array_resize_up()
            times_up.append(time.perf_counter_ns() - t0)
        med_up_ns = statistics.median(times_up)

        times_low = []
        for _ in range(10):
            arr = make_array(cap // 4, cap)
            t0 = time.perf_counter_ns()
            arr.array_resize_low()
            times_low.append(time.perf_counter_ns() - t0)
        med_low_ns = statistics.median(times_low)

        rows.append([str(cap), f"{med_up_ns / 1000:.3f}", f"{med_low_ns / 1000:.3f}", f"{med_up_ns / cap:.3f}", f"{med_low_ns / (cap // 4):.3f}"])

    print_table(headers, rows)


class Counting_Array(Dynamic_Array):
    def __init__(self):
        super().__init__()
        self.up_count = 0
        self.up_copies = 0
        self.low_count = 0
        self.low_copies = 0

    def array_resize_up(self):
        self.up_count += 1
        self.up_copies += self.length
        super().array_resize_up()

    def array_resize_low(self):
        self.low_count += 1
        self.low_copies += self.length
        super().array_resize_low()


class Counting_Heap(Min_Heap):
    pushes = 0
    max_size = 0

    def push(self, vertex, path_weight):
        super().push(vertex, path_weight)
        Counting_Heap.pushes += 1
        if self.length > Counting_Heap.max_size:
            Counting_Heap.max_size = self.length


def count_heap(graph, s):
    Counting_Heap.pushes = 0
    Counting_Heap.max_size = 0
    original = structures.Min_Heap
    structures.Min_Heap = Counting_Heap
    graph.dist(s)
    structures.Min_Heap = original
    return Counting_Heap.pushes, Counting_Heap.max_size


def median_call(op, restore=None, arg=None, repeats=10):
    times = []
    for _ in range(repeats):
        a = arg() if arg is not None else None
        t0 = time.perf_counter_ns()
        op(a)
        times.append(time.perf_counter_ns() - t0)
        if restore is not None:
            restore(a)
    return times


def random_edges(n, m, max_weight=1000000000, loops=True):
    seen = set()
    edges = []
    while len(edges) < m:
        u = random.randrange(n)
        v = random.randrange(n)
        if (u, v) in seen or (not loops and u == v):
            continue
        seen.add((u, v))
        edges.append((u, v, random.randint(0, max_weight)))
    return edges


def build_graph(n, edges):
    graph = Graph(n)
    for u, v, w in edges:
        graph.edge(u, v, w)
    return graph


def find_source(n, edges, need):
    adj = [[] for _ in range(n)]
    for u, v, w in edges:
        adj[u].append(v)
    best = (0, 0)
    for s in random.sample(range(n), min(n, 100)):
        seen = [False] * n
        seen[s] = True
        stack = [s]
        count = 1
        while stack:
            u = stack.pop()
            for v in adj[u]:
                if not seen[v]:
                    seen[v] = True
                    count += 1
                    stack.append(v)
        if count >= need:
            return s
        if count > best[0]:
            best = (count, s)
    return best[1]


def f_nm(n, m):
    return (n + m) * math.log2(n + m + 2)


def reachable_count(distances):
    return sum(1 for x in distances if x != INFINITY)


def table_dynamic_array_amortized():
    sizes = [256, 512, 1024, 2048, 4096, 8192, 16384]
    headers = ["d", "Копий на одно добавление", "Перестроек вверх", "Копий на одно удаление", "Перестроек вниз"]
    rows = []

    for d in sizes:
        arr = Counting_Array()
        for v in range(d):
            arr.add(v, 1)
        up_copies, up_count = arr.up_copies, arr.up_count
        for v in range(d):
            arr.delete(v)
        rows.append([str(d), f"{up_copies / d:.3f}", str(up_count), f"{arr.low_copies / d:.3f}", str(arr.low_count)])

    print_table(headers, rows)


def table_dynamic_array_boundary():
    headers = ["Граница", "Чередований", "Перестроек вверх", "Перестроек вниз"]
    rows = []
    cycles = 10000

    arr = Counting_Array()
    arr.capacity = 1024
    arr.destinations = list(range(257)) + [-1] * (1024 - 257)
    arr.weights = [1] * 257 + [-1] * (1024 - 257)
    arr.length = 257
    for _ in range(cycles):
        arr.delete(256)
        arr.add(256, 1)
    rows.append(["сжатие (length = capacity/4 + 1)", str(cycles), str(arr.up_count), str(arr.low_count)])

    arr = Counting_Array()
    arr.capacity = 1024
    arr.destinations = list(range(1024))
    arr.weights = [1] * 1024
    arr.length = 1024
    for _ in range(cycles):
        arr.add(5000, 1)
        arr.delete(5000)
    rows.append(["рост (length = capacity)", str(cycles), str(arr.up_count), str(arr.low_count)])

    print_table(headers, rows)


def table_min_heap_methods():
    sizes = [1000, 2000, 4000, 8000, 16000, 32000, 64000, 128000]
    headers = ["N", "push: случайные", "push: больше всех", "push: меньше всех", "pop: случайные", "pop: равные", "is_empty"]
    rows = []

    for N in sizes:
        batch = min(1000, N // 2)
        results = []
        for kind in ["push_rand", "push_big", "push_small", "pop_rand", "pop_eq", "is_empty"]:
            times = []
            for _ in range(10):
                heap = Min_Heap(N + batch)
                for i in range(N):
                    heap.push(i, 7 if kind == "pop_eq" else random.randint(0, 1000000000))
                if kind == "push_rand":
                    keys = [random.randint(0, 1000000000) for _ in range(batch)]
                elif kind == "push_big":
                    keys = [1000000001 + i for i in range(batch)]
                else:
                    keys = [-1 - i for i in range(batch)]

                t0 = time.perf_counter_ns()
                if kind.startswith("push"):
                    for i in range(batch):
                        heap.push(N + i, keys[i])
                elif kind.startswith("pop"):
                    for _ in range(batch):
                        heap.pop()
                else:
                    for _ in range(batch):
                        heap.is_empty()
                times.append((time.perf_counter_ns() - t0) / batch)
            results.append(statistics.median(times) / 1000)

        rows.append([str(N)] + [f"{x:.3f}" for x in results])

    print_table(headers, rows)


def table_min_heap_sort():
    sizes = [1000, 2000, 4000, 8000, 16000, 32000, 64000, 128000]
    headers = ["N", "Медиана, мс", "Разброс, мс", "t / (N·log₂N), нс"]
    rows = []

    for N in sizes:
        times = []
        for _ in range(10):
            keys = [random.randint(0, 1000000000) for _ in range(N)]
            heap = Min_Heap(N)
            t0 = time.perf_counter_ns()
            for i in range(N):
                heap.push(i, keys[i])
            for _ in range(N):
                heap.pop()
            times.append(time.perf_counter_ns() - t0)
        med = statistics.median(times)
        rows.append([str(N), f"{med / 1e6:.1f}", f"{(max(times) - min(times)) / 1e6:.1f}", f"{med / (N * math.log2(N)):.0f}"])

    print_table(headers, rows)


def table_graph_init():
    sizes = [1000, 2000, 4000, 8000, 16000, 32000, 64000, 100000]
    headers = ["n", "Медиана, мс", "Разброс, мс", "t/n, нс"]
    rows = []

    for n in sizes:
        calls = max(10, 2000000 // n)
        times = []
        for _ in range(10):
            t0 = time.perf_counter_ns()
            for _ in range(calls):
                Graph(n)
            times.append((time.perf_counter_ns() - t0) / calls)
        med = statistics.median(times)
        rows.append([str(n), f"{med / 1e6:.4f}", f"{(max(times) - min(times)) / 1e6:.4f}", f"{med / n:.2f}"])

    print_table(headers, rows)


def table_graph_edge_delete_degree():
    degrees = [800, 1600, 3200, 6400, 12800, 25600, 51200]
    headers = ["d(u)", "EDGE новое", "EDGE замена (последний)", "EDGE замена (первый)", "DEL последний", "DEL отсутствующий", "DEL первый"]
    rows = []

    for d in degrees:
        graph = Graph(d + 200)
        graph.adjacency_list[0] = make_array(d, 2 * d)
        graph.edges_count = d
        arr = graph.adjacency_list[0]

        times = median_call(lambda a: graph.edge(0, d + 10, 5), lambda a: graph.delete(0, d + 10))
        med_new = statistics.median(times) / 1000

        times = median_call(lambda a: graph.edge(0, d - 1, 7))
        med_edge_last = statistics.median(times) / 1000

        times = median_call(lambda a: graph.edge(0, 0, 9))
        med_edge_first = statistics.median(times) / 1000

        times = median_call(lambda a: graph.delete(0, d - 1), lambda a: graph.edge(0, d - 1, 1))
        med_del_last = statistics.median(times) / 1000

        times = median_call(lambda a: graph.delete(0, d + 99))
        med_del_miss = statistics.median(times) / 1000

        times = median_call(lambda a: graph.delete(0, a), lambda a: graph.edge(0, a, 1), lambda: arr.destinations[0])
        med_del_first = statistics.median(times) / 1000

        rows.append([str(d), f"{med_new:.2f}", f"{med_edge_last:.2f}", f"{med_edge_first:.2f}",
                     f"{med_del_last:.2f}", f"{med_del_miss:.2f}", f"{med_del_first:.2f}"])

    print_table(headers, rows)


def table_graph_edge_delete_sparse():
    sizes = [1000, 2000, 4000, 8000, 16000, 32000, 64000, 100000]
    headers = ["n", "m", "EDGE: медиана", "EDGE: разброс", "DEL: медиана", "DEL: разброс"]
    rows = []
    batch = 2000

    for n in sizes:
        edges = random_edges(n, 2 * n)
        used = {(u, v) for u, v, w in edges}
        graph = build_graph(n, edges)
        new_edges = []
        while len(new_edges) < batch:
            u = random.randrange(n)
            v = random.randrange(n)
            if (u, v) not in used:
                used.add((u, v))
                new_edges.append((u, v, 5))

        times_edge = []
        times_del = []
        for _ in range(10):
            t0 = time.perf_counter_ns()
            for u, v, w in new_edges:
                graph.edge(u, v, w)
            times_edge.append((time.perf_counter_ns() - t0) / batch)

            t0 = time.perf_counter_ns()
            for u, v, w in new_edges:
                graph.delete(u, v)
            times_del.append((time.perf_counter_ns() - t0) / batch)

        rows.append([str(n), str(2 * n),
                     f"{statistics.median(times_edge) / 1000:.2f}", f"{(max(times_edge) - min(times_edge)) / 1000:.2f}",
                     f"{statistics.median(times_del) / 1000:.2f}", f"{(max(times_del) - min(times_del)) / 1000:.2f}"])

    print_table(headers, rows)


def table_graph_dist_n():
    sizes = [1000, 2000, 4000, 8000, 16000, 32000, 64000, 100000]
    headers = ["n", "m", "Достижимо пунктов", "Медиана, мс", "Разброс, мс", "Отношение к предыдущему размеру", "t / f(n, m), нс"]
    rows = []
    prev = None

    for n in sizes:
        m = 2 * n
        edges = random_edges(n, m)
        graph = build_graph(n, edges)
        s = find_source(n, edges, n // 2)
        reachable = reachable_count(graph.dist(s))

        times = []
        for _ in range(10):
            t0 = time.perf_counter_ns()
            graph.dist(s)
            times.append(time.perf_counter_ns() - t0)
        med = statistics.median(times)
        ratio = "-" if prev is None else f"{med / prev:.2f}"
        prev = med
        rows.append([str(n), str(m), str(reachable), f"{med / 1e6:.1f}", f"{(max(times) - min(times)) / 1e6:.1f}",
                     ratio, f"{med / f_nm(n, m):.1f}"])

    print_table(headers, rows)


def table_graph_dist_m():
    n = 10000
    edges_counts = [20000, 40000, 80000, 160000, 200000]
    headers = ["m", "Достижимо пунктов", "Медиана, мс", "Разброс, мс", "t / f(n, m), нс"]
    rows = []

    for m in edges_counts:
        edges = random_edges(n, m)
        graph = build_graph(n, edges)
        s = find_source(n, edges, n // 2)
        reachable = reachable_count(graph.dist(s))

        times = []
        for _ in range(10):
            t0 = time.perf_counter_ns()
            graph.dist(s)
            times.append(time.perf_counter_ns() - t0)
        med = statistics.median(times)
        rows.append([str(m), str(reachable), f"{med / 1e6:.1f}", f"{(max(times) - min(times)) / 1e6:.1f}", f"{med / f_nm(n, m):.1f}"])

    print_table(headers, rows)


def table_graph_dist_cases():
    n = 20000
    cases = []

    chain = [(i, i + 1, random.randint(0, 1000000000)) for i in range(n - 1)]
    cases.append(("цепочка, s в конце", n, chain, n - 1))
    cases.append(("цепочка", n, chain, 0))

    base = random_edges(n, 2 * n)
    has_out = set(u for u, v, w in base)
    s_dead = next(v for v in range(n) if v not in has_out)
    s_big = find_source(n, base, n // 2)
    cases.append(("s без исходящих рёбер", n, base, s_dead))
    cases.append(("все веса равны 1", n, [(u, v, 1) for u, v, w in base], s_big))
    cases.append(("все веса равны 0", n, [(u, v, 0) for u, v, w in base], s_big))
    cases.append(("случайная, m=2n", n, base, s_big))

    cases.append(("плотная, n=632", 632, random_edges(632, 199000, loops=False), 0))
    cases.append(("звезда из s", n, [(0, v, random.randint(0, 1000000000)) for v in range(1, n)], 0))
    cases.append(("плотный DAG, (j-i)^2", 600, [(i, j, (j - i) ** 2) for i in range(600) for j in range(i + 1, 600)], 0))

    headers = ["Случай", "n", "m", "Достижимо", "Медиана, мс", "Разброс, мс", "Вставок", "Макс. размер кучи", "Вставок / (m+1)", "t / f(n, m), нс"]
    results = []

    for name, nn, edges, s in cases:
        graph = build_graph(nn, edges)
        m = len(edges)
        reachable = reachable_count(graph.dist(s))

        times = []
        for _ in range(10):
            t0 = time.perf_counter_ns()
            graph.dist(s)
            times.append(time.perf_counter_ns() - t0)
        pushes, max_size = count_heap(graph, s)
        med = statistics.median(times)
        results.append((med, [name, str(nn), str(m), str(reachable), f"{med / 1e6:.2f}", f"{(max(times) - min(times)) / 1e6:.2f}",
                              str(pushes), str(max_size), f"{pushes / (m + 1):.2f}", f"{med / f_nm(nn, m):.1f}"]))

    results.sort(key=lambda x: x[0])
    print_table(headers, [r[1] for r in results])


def run_main(text):
    t0 = time.perf_counter()
    subprocess.run([sys.executable, os.path.join(os.path.dirname(os.path.abspath(__file__)), "main.py")], input=text.encode(), stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=True)
    return time.perf_counter() - t0


def table_dist_output():
    sizes = [1000, 2000, 4000, 8000, 16000, 32000, 64000, 100000]
    headers = ["n", "Медиана, мс", "Разброс, мс", "мкс на пункт"]
    rows = []

    for n in sizes:
        with_dist = f"1\n2\nINIT {n}\nDIST 0\n"
        without_dist = f"1\n1\nINIT {n}\n"
        run_main(without_dist)
        diffs = []
        for _ in range(5):
            a = run_main(with_dist)
            b = run_main(without_dist)
            diffs.append((a - b) * 1000)
        med = statistics.median(diffs)
        rows.append([str(n), f"{med:.1f}", f"{max(diffs) - min(diffs):.1f}", f"{med * 1000 / n:.2f}"])

    print_table(headers, rows)


def table_main_scenarios():
    sizes = [2048, 4096, 8192, 18000]
    ks = [0, 1, 2, 5, 10, 20]
    limits = {2048: "0.45", 4096: "0.50", 8192: "0.60"}
    headers = ["n", "m = 3n"] + [f"K = {k}" for k in ks] + ["Лимит DIST, с"]
    rows = []

    for n in sizes:
        edges = random_edges(n, 3 * n)
        s = find_source(n, edges, n // 2)
        edge_lines = "".join(f"EDGE {u} {v} {w}\n" for u, v, w in edges)
        run_main("1\n1\nINIT 1\n")
        row = [str(n), str(3 * n)]
        for k in ks:
            text = f"1\n{1 + 3 * n + k}\nINIT {n}\n" + edge_lines + f"DIST {s}\n" * k
            times = [run_main(text) for _ in range(7)]
            row.append(f"{statistics.median(times):.3f}")
        row.append(limits.get(n, "-"))
        rows.append(row)

    print_table(headers, rows)


def table_memory_network():
    sizes = [10000, 20000, 40000, 80000, 160000, 200000]
    headers = ["m", "n", "Сеть, МиБ", "Байт на соединение", "Доп. пик DIST, МиБ"]
    rows = []

    for m in sizes:
        n = m // 2
        edges = random_edges(n, m)
        s = find_source(n, edges, n // 2)
        text_edges = [(str(u), str(v), str(w)) for u, v, w in edges]

        tracemalloc.start()
        base = tracemalloc.get_traced_memory()[0]
        graph = Graph(n)
        for a, b, c in text_edges:
            graph.edge(int(a), int(b), int(c))
        now = tracemalloc.get_traced_memory()[0]
        tracemalloc.reset_peak()
        graph.dist(s)
        peak = tracemalloc.get_traced_memory()[1]
        tracemalloc.stop()

        rows.append([str(m), str(n), f"{(now - base) / 1048576:.2f}", f"{(now - base) / m:.0f}", f"{(peak - now) / 1048576:.2f}"])

    print_table(headers, rows)


def memory_after_emptying(count, compress):
    per_vertex = 500
    original = Dynamic_Array.array_resize_low
    if not compress:
        Dynamic_Array.array_resize_low = lambda self: None

    tracemalloc.start()
    graph = Graph(per_vertex + 1)
    base = tracemalloc.get_traced_memory()[0]
    for v in range(count):
        for t in range(per_vertex):
            graph.edge(v, t, 1)
        for t in range(per_vertex):
            graph.delete(v, t)
    now = tracemalloc.get_traced_memory()[0]
    slots = sum(a.capacity for a in graph.adjacency_list if a is not None)
    tracemalloc.stop()

    Dynamic_Array.array_resize_low = original
    return slots, now - base


def table_memory_residual():
    counts = [10, 20, 50, 100]
    headers = ["Вершин заполнено по очереди", "Слотов без сжатия", "Слотов со сжатием", "Память без сжатия, МиБ", "Память со сжатием, МиБ"]
    rows = []

    for c in counts:
        slots_off, mem_off = memory_after_emptying(c, False)
        slots_on, mem_on = memory_after_emptying(c, True)
        rows.append([str(c), str(slots_off), str(slots_on), f"{mem_off / 1048576:.3f}", f"{mem_on / 1048576:.3f}"])

    print_table(headers, rows)


if __name__ == "__main__":
    random.seed(20260514)

    print("Таблица 11 - Время одного вызова методов Dynamic_Array при росте length, мкс (медиана)")
    table_dynamic_array_methods()
    print("Таблица 12 - Время перестроек Dynamic_Array при росте ёмкости")
    table_dynamic_array_resizes()
    print("Таблица 13 - Перестройки динамического массива при d добавлениях и d удалениях")
    table_dynamic_array_amortized()
    print("Проверка дребезга на границе перестройки")
    table_dynamic_array_boundary()
    print("Таблица 14 - Время одной операции Min_Heap при росте размера N, мкс (медиана)")
    table_min_heap_methods()
    print("Таблица 15 - Время N вставок и N извлечений")
    table_min_heap_sort()
    print("Таблица 16 - Время INIT при росте n")
    table_graph_init()
    print("Таблица 17 - Время одной операции EDGE и DEL при росте d(u), мкс (медиана)")
    table_graph_edge_delete_degree()
    print("Таблица 18 - Время одной операции в разреженной сети (m = 2n), мкс")
    table_graph_edge_delete_sparse()
    print("Таблица 19 - Время DIST при росте n (m = 2n)")
    table_graph_dist_n()
    print("Таблица 20 - Время DIST при росте m (n = 10000)")
    table_graph_dist_m()
    print("Таблица 21 - Время DIST, число вставок и размер кучи на разных входах (n = 20000, если не указано иное)")
    table_graph_dist_cases()
    print("Таблица 22 - Время вывода DIST в зависимости от n")
    table_dist_output()
    print("Таблица 23 - Время работы main.py на модельных сценариях, с (медиана из 7 запусков)")
    table_main_scenarios()
    print("Таблица 24 - Память сети и пик DIST")
    table_memory_network()
    print("Таблица 25 - Остаточная ёмкость после опустошения вершин по очереди (в конце m = 0)")
    table_memory_residual()
