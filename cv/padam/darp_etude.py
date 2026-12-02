"""Etude personnelle : dial-a-ride simplifie, un vehicule, deux heuristiques.

Ce n'est pas un solveur de production. Les instances sont synthetiques,
la graine est fixe, et les deux politiques voient exactement les memes requetes.
"""

from __future__ import annotations

import math
import random
from dataclasses import dataclass


DEPOT = 0


@dataclass(frozen=True)
class Request:
    pickup: int
    dropoff: int
    demand: int
    earliest_pickup: int
    latest_pickup: int
    earliest_dropoff: int
    latest_dropoff: int


@dataclass(frozen=True)
class Instance:
    travel: list[list[int]]
    requests: list[Request]
    capacity: int
    horizon: int


def travel_matrix(coords: list[tuple[float, float]]) -> list[list[int]]:
    n = len(coords)
    matrix = [[0] * n for _ in range(n)]
    for i, (x1, y1) in enumerate(coords):
        for j, (x2, y2) in enumerate(coords):
            matrix[i][j] = int(round(math.hypot(x1 - x2, y1 - y2)))
    return matrix


def make_instance(seed: int, n_requests: int, capacity: int) -> Instance:
    rng = random.Random(seed)
    coords = [(0.0, 0.0)]
    for _ in range(n_requests * 2):
        coords.append((rng.uniform(0, 40), rng.uniform(0, 40)))
    travel = travel_matrix(coords)
    requests: list[Request] = []
    for k in range(n_requests):
        pickup = 1 + 2 * k
        dropoff = pickup + 1
        direct = travel[pickup][dropoff]
        earliest = rng.randint(0, 80)
        latest_pickup = earliest + rng.randint(15, 40)
        requests.append(
            Request(
                pickup=pickup,
                dropoff=dropoff,
                demand=rng.choice([1, 1, 1, 2]),
                earliest_pickup=earliest,
                latest_pickup=latest_pickup,
                earliest_dropoff=earliest,
                latest_dropoff=latest_pickup + direct + rng.randint(10, 30),
            )
        )
    return Instance(travel=travel, requests=requests, capacity=capacity, horizon=200)


def route_cost(travel: list[list[int]], nodes: list[int]) -> int:
    return sum(travel[a][b] for a, b in zip(nodes, nodes[1:]))


def simulate(instance: Instance, picks: list[tuple[int, int]]) -> tuple[bool, int, int]:
    """picks: list of (request_index, +demand at pickup / -demand at dropoff) in visit order,
    encoded as (request_index, phase) with phase 0 pickup, 1 dropoff.
    Returns ok, distance, finish_time.
    """
    nodes = [DEPOT]
    time = 0
    load = 0
    opened: dict[int, int] = {}
    for req_index, phase in picks:
        req = instance.requests[req_index]
        node = req.pickup if phase == 0 else req.dropoff
        time += instance.travel[nodes[-1]][node]
        nodes.append(node)
        if phase == 0:
            if time > req.latest_pickup:
                return False, 0, 0
            time = max(time, req.earliest_pickup)
            load += req.demand
            opened[req_index] = time
        else:
            if req_index not in opened or time > req.latest_dropoff:
                return False, 0, 0
            time = max(time, req.earliest_dropoff)
            load -= req.demand
        if load < 0 or load > instance.capacity or time > instance.horizon:
            return False, 0, 0
    time += instance.travel[nodes[-1]][DEPOT]
    nodes.append(DEPOT)
    if time > instance.horizon:
        return False, 0, 0
    return True, route_cost(instance.travel, nodes), time


def insert(instance: Instance, route: list[tuple[int, int]], req_index: int) -> tuple[list[tuple[int, int]], int] | None:
    best: tuple[list[tuple[int, int]], int] | None = None
    for i in range(len(route) + 1):
        for j in range(i + 1, len(route) + 2):
            candidate = route[:i] + [(req_index, 0)] + route[i:j - 1] + [(req_index, 1)] + route[j - 1 :]
            ok, distance, _ = simulate(instance, candidate)
            if ok and (best is None or distance < best[1]):
                best = (candidate, distance)
    return best


def solve(instance: Instance, order: list[int]) -> tuple[int, int, int]:
    route: list[tuple[int, int]] = []
    served = 0
    for req_index in order:
        placed = insert(instance, route, req_index)
        if placed is None:
            continue
        route, _ = placed
        served += 1
    ok, distance, _ = simulate(instance, route)
    if not ok:
        raise RuntimeError("route finale non faisable")
    return served, len(instance.requests) - served, distance


def tightness(instance: Instance, index: int) -> int:
    req = instance.requests[index]
    return req.latest_pickup - req.earliest_pickup


def run_policy(instance: Instance, name: str, order: list[int]) -> dict[str, int | str]:
    served, rejected, distance = solve(instance, order)
    return {
        "politique": name,
        "servies": served,
        "refusees": rejected,
        "distance": distance,
    }


def compare(seed: int, n_requests: int = 12, capacity: int = 3) -> list[dict[str, int | str]]:
    instance = make_instance(seed, n_requests, capacity)
    given = list(range(n_requests))
    tight = sorted(given, key=lambda index: tightness(instance, index))
    return [
        run_policy(instance, "insertion dans l'ordre tire", given),
        run_policy(instance, "fenetres les plus serrees d'abord", tight),
    ]


def main() -> None:
    print("graine, politique, servies, refusees, distance")
    served_a = served_b = 0
    distance_a = distance_b = 0
    for seed in range(20):
        rows = compare(seed)
        served_a += int(rows[0]["servies"])
        served_b += int(rows[1]["servies"])
        distance_a += int(rows[0]["distance"])
        distance_b += int(rows[1]["distance"])
        if seed < 3:
            for row in rows:
                print(
                    f"{seed}, {row['politique']}, {row['servies']}, {row['refusees']}, {row['distance']}"
                )
    print(
        f"total sur 20 instances de 12 requetes : "
        f"ordre tire {served_a} servies / distance {distance_a} ; "
        f"fenetres serrees {served_b} servies / distance {distance_b}"
    )


if __name__ == "__main__":
    main()
