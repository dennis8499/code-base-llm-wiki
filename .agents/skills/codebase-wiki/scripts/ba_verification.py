"""Typed, finite BA model validation and counterexample exploration."""
from __future__ import annotations

from collections import deque
from dataclasses import dataclass
import hashlib
import json
from operator import add, eq, ge, gt, le, lt, ne, sub
from pathlib import Path
import re
from time import monotonic
from typing import Iterator

MODEL_SCHEMA = "codebase-wiki-ba-model/v1"
RESULT_SCHEMA = "codebase-wiki-ba-result/v1"
MAX_MODEL_BYTES = 1024 * 1024
MAX_INTEGER = 10**12
MAX_EXAMPLES = 200
IDENTIFIER = re.compile(r"[A-Za-z][A-Za-z0-9_.-]{0,63}\Z")

Scalar = bool | int | str
State = dict[str, Scalar]


class ModelError(ValueError):
    """The model cannot be interpreted under the v1 contract."""


class ModelBoundary(ValueError):
    """An enabled action reaches a value outside the declared model."""


@dataclass(frozen=True)
class Domain:
    sort: type
    values: tuple[Scalar, ...] | range


@dataclass(frozen=True)
class Expr:
    op: str
    sort: type
    atom: Scalar | None = None
    args: tuple[Expr, ...] = ()


@dataclass(frozen=True)
class Rule:
    id: str
    refs: tuple[str, ...]
    when: Expr
    outcome: Expr


@dataclass(frozen=True)
class Table:
    id: str
    refs: tuple[str, ...]
    inputs: dict[str, Domain]
    complete: bool
    rules: tuple[Rule, ...]


@dataclass(frozen=True)
class Action:
    id: str
    refs: tuple[str, ...]
    when: Expr
    updates: dict[str, Expr]


@dataclass(frozen=True)
class Property:
    id: str
    refs: tuple[str, ...]
    expect: Expr


@dataclass(frozen=True)
class Flow:
    id: str
    refs: tuple[str, ...]
    fields: dict[str, Domain]
    initial: tuple[State, ...]
    actions: tuple[Action, ...]
    terminal: Expr | None
    invariants: tuple[Property, ...]
    goals: tuple[Property, ...]


@dataclass(frozen=True)
class Model:
    sha256: str
    document_sha256: str
    assumptions: tuple[str, ...]
    tables: tuple[Table, ...]
    flows: tuple[Flow, ...]


def _object(value, required, optional=()):
    if not isinstance(value, dict) or not set(required) <= value.keys() or value.keys() - set(required) - set(optional):
        raise ModelError(f"expected object fields {', '.join(required)} (optional {', '.join(optional) or 'none'})")
    return value


def _array(value, label, *, minimum=0, maximum=256):
    if not isinstance(value, list) or not minimum <= len(value) <= maximum:
        raise ModelError(f"{label} must contain {minimum} to {maximum} items")
    return value


def _text(value, label):
    if not isinstance(value, str) or not value.strip() or len(value) > 1024 or "\0" in value:
        raise ModelError(f"{label} must be nonempty text of at most 1024 characters")
    value.encode("utf-8")
    return value


def _identifier(value):
    if not isinstance(value, str) or not IDENTIFIER.fullmatch(value):
        raise ModelError("model IDs and variable names must be portable ASCII identifiers")
    return value


def _refs(item):
    return tuple(_text(ref, "BA reference") for ref in _array(item["refs"], "refs", minimum=1, maximum=16))


def _unique(items, label):
    result = tuple(items)
    if len({item.id for item in result}) != len(result):
        raise ModelError(f"{label} contains duplicate IDs")
    return result


def _integer(value):
    if type(value) is not int or not -MAX_INTEGER <= value <= MAX_INTEGER:
        raise ModelError(f"integer literals and bounds must be between {-MAX_INTEGER} and {MAX_INTEGER}")
    return value


def _domains(value):
    if not isinstance(value, dict) or len(value) > 64:
        raise ModelError("variable domains must be an object with at most 64 entries")
    result = {}
    for name, raw in value.items():
        _identifier(name)
        item = _object(raw, ("type",), ("min", "max", "values"))
        kind = item["type"]
        if kind == "boolean":
            _object(item, ("type",))
            domain = Domain(bool, (False, True))
        elif kind == "integer":
            _object(item, ("type", "min", "max"))
            low, high = _integer(item["min"]), _integer(item["max"])
            if high < low:
                raise ModelError(f"{name} has an empty integer domain")
            domain = Domain(int, range(low, high + 1))
        elif kind == "enum":
            _object(item, ("type", "values"))
            values = tuple(_text(v, "enum label") for v in _array(item["values"], "values", minimum=1))
            if len(set(values)) != len(values):
                raise ModelError(f"{name} has repeated enum labels")
            domain = Domain(str, values)
        else:
            raise ModelError(f"{name} has an unsupported domain type")
        result[name] = domain
    return result


BINARY = {"eq": eq, "ne": ne, "lt": lt, "le": le, "gt": gt, "ge": ge, "add": add, "sub": sub}


def _expr(value, domains, expected=None, depth=0):
    if depth > 32:
        raise ModelError("expression nesting exceeds 32")
    if type(value) in (bool, int, str):
        if type(value) is int:
            _integer(value)
        elif type(value) is str:
            _text(value, "string literal")
        expression = Expr("literal", type(value), value)
    else:
        row = _array(value, "expression", minimum=2, maximum=33)
        op = _identifier(row[0])
        if op == "var":
            if len(row) != 2 or _identifier(row[1]) not in domains:
                raise ModelError("expression references an unknown variable")
            expression = Expr(op, domains[row[1]].sort, row[1])
        else:
            args = tuple(_expr(arg, domains, depth=depth + 1) for arg in row[1:])
            types = tuple(arg.sort for arg in args)
            if op in ("and", "or") and len(args) >= 2 and all(kind is bool for kind in types):
                expression = Expr(op, bool, args=args)
            elif op == "not" and types == (bool,):
                expression = Expr(op, bool, args=args)
            elif op in ("eq", "ne") and len(args) == 2 and types[0] is types[1]:
                expression = Expr(op, bool, args=args)
            elif op in ("lt", "le", "gt", "ge", "add", "sub") and types == (int, int):
                expression = Expr(op, int if op in ("add", "sub") else bool, args=args)
            elif op == "if" and len(args) == 3 and types[0] is bool and types[1] is types[2]:
                expression = Expr(op, types[1], args=args)
            else:
                raise ModelError(f"unsupported or ill-typed operator {op}")
    if expected is not None and expression.sort is not expected:
        raise ModelError(f"expected a {expected.__name__} expression")
    return expression


def _table(raw):
    item = _object(raw, ("id", "refs", "inputs", "complete", "rules"))
    domains = _domains(item["inputs"])
    if type(item["complete"]) is not bool:
        raise ModelError("complete must be boolean")
    rules = []
    for raw_rule in _array(item["rules"], "rules", minimum=1):
        rule = _object(raw_rule, ("id", "refs", "when", "outcome"))
        rules.append(Rule(_identifier(rule["id"]), _refs(rule), _expr(rule["when"], domains, bool),
                          _expr(rule["outcome"], domains)))
    if len({rule.outcome.sort for rule in rules}) != 1:
        raise ModelError("all outcomes in a decision table must have the same type")
    return Table(_identifier(item["id"]), _refs(item), domains, item["complete"], _unique(rules, "rules"))


def _state(raw, domains):
    item = _object(raw, tuple(domains))
    for name, domain in domains.items():
        if type(item[name]) is not domain.sort or item[name] not in domain.values:
            raise ModelError(f"initial value for {name} is outside its domain")
    return {name: item[name] for name in domains}


def _properties(items, domains, label):
    result = []
    for raw in _array(items, label):
        item = _object(raw, ("id", "refs", "expect"))
        result.append(Property(_identifier(item["id"]), _refs(item), _expr(item["expect"], domains, bool)))
    return _unique(result, label)


def _flow(raw):
    item = _object(raw, ("id", "refs", "state", "initial", "actions"), ("terminal", "invariants", "goals"))
    domains = _domains(item["state"])
    initial = tuple(_state(row, domains) for row in _array(item["initial"], "initial", minimum=1))
    actions = []
    for raw_action in _array(item["actions"], "actions"):
        action = _object(raw_action, ("id", "refs", "when", "set"))
        updates = _object(action["set"], (), tuple(domains))
        actions.append(Action(_identifier(action["id"]), _refs(action), _expr(action["when"], domains, bool),
                              {name: _expr(expr, domains, domains[name].sort) for name, expr in updates.items()}))
    terminal = _expr(item["terminal"], domains, bool) if "terminal" in item else None
    return Flow(_identifier(item["id"]), _refs(item), domains, initial, _unique(actions, "actions"), terminal,
                _properties(item.get("invariants", []), domains, "invariants"),
                _properties(item.get("goals", []), domains, "goals"))


def _json_object(pairs):
    result = dict(pairs)
    if len(pairs) != len(result):
        raise ModelError("model contains repeated JSON keys")
    return result


def parse_model(raw: bytes) -> Model:
    if len(raw) > MAX_MODEL_BYTES:
        raise ModelError("model exceeds 1 MiB")
    try:
        data = json.loads(raw.decode("utf-8-sig"), object_pairs_hook=_json_object)
        item = _object(data, ("schema", "document_sha256"), ("assumptions", "tables", "flows"))
        digest = item["document_sha256"]
        if item["schema"] != MODEL_SCHEMA or not isinstance(digest, str) or not re.fullmatch(r"[a-f0-9]{64}", digest):
            raise ModelError("expected v1 schema and a lowercase SHA-256 of the BA document")
        tables = tuple(_table(row) for row in _array(item.get("tables", []), "tables"))
        flows = tuple(_flow(row) for row in _array(item.get("flows", []), "flows"))
        if not tables and not flows:
            raise ModelError("model must include a decision table or workflow")
        _unique((*tables, *flows), "model")
        assumptions = tuple(_text(row, "assumption") for row in _array(item.get("assumptions", []), "assumptions"))
    except (UnicodeError, RecursionError, ValueError) as error:
        raise ModelError(str(error)) from error
    return Model(hashlib.sha256(raw).hexdigest(), digest, assumptions, tables, flows)


def read_model(path: Path) -> Model:
    with path.open("rb") as stream:
        return parse_model(stream.read(MAX_MODEL_BYTES + 1))


def evaluate(expr: Expr, state: State):
    """Evaluate the validated expression tree, including symbolic scalar inputs."""
    if expr.op == "literal":
        return expr.atom
    if expr.op == "var":
        return state[expr.atom]
    if expr.op == "and":
        return all(evaluate(arg, state) for arg in expr.args)
    if expr.op == "or":
        return any(evaluate(arg, state) for arg in expr.args)
    if expr.op == "not":
        return not evaluate(expr.args[0], state)
    if expr.op == "if":
        return evaluate(expr.args[1] if evaluate(expr.args[0], state) else expr.args[2], state)
    return BINARY[expr.op](*(evaluate(arg, state) for arg in expr.args))


def action_result(flow: Flow, action: Action, state: State) -> State:
    updated = {name: evaluate(expr, state) for name, expr in action.updates.items()}
    for name, value in updated.items():
        domain = flow.fields[name]
        # Range membership uses identity-sensitive optimizations on symbolic integers.
        inside = domain.values.start <= value < domain.values.stop if isinstance(domain.values, range) else value in domain.values
        if not inside:
            raise ModelBoundary(name)
    return {**state, **updated}


def replay(flow: Flow, initial: int, action_ids) -> Iterator[State]:
    actions = {action.id: action for action in flow.actions}
    state = flow.initial[initial]
    yield state
    for action_id in action_ids:
        action = actions[action_id]
        if not evaluate(action.when, state):
            raise ModelError(f"disabled action {action_id}")
        state = action_result(flow, action, state)
        yield state


def input_cases(domains: dict[str, Domain]) -> Iterator[State]:
    """Enumerate lazily, so a large interval does not allocate an entire product."""
    entries = tuple(domains.items())
    assignment = {}

    def visit(index):
        if index == len(entries):
            yield assignment.copy()
            return
        name, domain = entries[index]
        for value in domain.values:
            assignment[name] = value
            yield from visit(index + 1)

    yield from visit(0)


class ExplorationLimit(Exception):
    pass


class Budget:
    def __init__(self, seconds, states, evaluations):
        self.deadline = monotonic() + seconds
        self.max_states = states
        self.max_evaluations = evaluations
        self.states = self.evaluations = 0

    def tick(self):
        if monotonic() >= self.deadline:
            raise ExplorationLimit("time-limit")
        if self.evaluations >= self.max_evaluations:
            raise ExplorationLimit("evaluation-limit")
        self.evaluations += 1

    def visit(self):
        if self.states >= self.max_states:
            raise ExplorationLimit("state-limit")
        self.states += 1


def _finding(result, kind, target, refs, **evidence):
    key = kind, target
    if key in result["_seen"]:
        return
    if len(result["findings"]) >= MAX_EXAMPLES:
        result["status"] = "partial"
        result["reason"] = "finding-limit"
        return
    result["_seen"].add(key)
    result["findings"].append({"kind": kind, "target": target, "refs": refs, **evidence})


def _check_table(table, result, budget):
    counts = dict.fromkeys((rule.id for rule in table.rules), 0)
    result["cases"] = 0
    result["rule_matches"] = counts
    for inputs in input_cases(table.inputs):
        matched = []
        for rule in table.rules:
            budget.tick()
            if evaluate(rule.when, inputs):
                counts[rule.id] += 1
                matched.append((rule, evaluate(rule.outcome, inputs)))
        result["cases"] += 1
        if table.complete and not matched:
            _finding(result, "missing-branch", table.id, table.refs, inputs=inputs)
        if matched and any(value != matched[0][1] for _, value in matched[1:]):
            # Report each incompatible pair once, with both BA locations.
            for index, (left, value) in enumerate(matched):
                for right, other in matched[index + 1:]:
                    budget.tick()
                    if value != other:
                        _finding(result, "rule-conflict", f"{left.id}/{right.id}", (*left.refs, *right.refs),
                                 inputs=inputs, outcomes={left.id: value, right.id: other})
    for rule in table.rules:
        if counts[rule.id] == 0:
            _finding(result, "inactive-rule", rule.id, rule.refs)


def _trace(state, parents, initial_states):
    actions = []
    final = state
    index, parent, action = parents[state]
    while parent is not None:
        actions.append(action)
        state = parent
        index, parent, action = parents[state]
    return {"initial_index": index, "initial": initial_states[index],
            "actions": list(reversed(actions)), "final": dict(zip(initial_states[index], final))}


def _check_flow(flow, result, budget):
    parents = {}
    queue = deque()
    names = tuple(flow.fields)
    goals = {prop.id: {"target": prop.id, "refs": prop.refs, "status": "unverified"} for prop in flow.goals}
    result["goals"] = list(goals.values())
    result["states"] = 0
    if flow.terminal is None:
        result["status"] = "partial"
        result["reason"] = "terminal-undefined"
    for index, initial in enumerate(flow.initial):
        key = tuple(initial[name] for name in names)
        if key not in parents:
            budget.visit()
            parents[key] = (index, None, None)
            queue.append(key)
    while queue:
        key = queue.popleft()
        state = dict(zip(names, key))
        result["states"] += 1
        budget.tick()
        for prop in flow.invariants:
            budget.tick()
            if ("invariant", prop.id) not in result["_seen"] and not evaluate(prop.expect, state):
                _finding(result, "invariant", prop.id, prop.refs, trace=_trace(key, parents, flow.initial))
        for prop in flow.goals:
            budget.tick()
            if goals[prop.id]["status"] == "unverified" and evaluate(prop.expect, state):
                goals[prop.id].update(status="reachable", trace=_trace(key, parents, flow.initial))
        enabled = False
        for action in flow.actions:
            budget.tick()
            if not evaluate(action.when, state):
                continue
            enabled = True
            try:
                updated = action_result(flow, action, state)
            except ModelBoundary as error:
                result["status"] = "partial"
                result["reason"] = "transition-outside-domain"
                _finding(result, "model-boundary", action.id, action.refs, field=str(error),
                         trace=_trace(key, parents, flow.initial))
                continue
            target = tuple(updated[name] for name in names)
            if target not in parents:
                budget.visit()
                parents[target] = (None, key, action.id)
                queue.append(target)
        if not enabled and flow.terminal is not None and not evaluate(flow.terminal, state):
            if ("deadlock", flow.id) not in result["_seen"]:
                _finding(result, "deadlock", flow.id, flow.refs, trace=_trace(key, parents, flow.initial))
    if result["status"] == "complete":
        for goal in goals.values():
            if goal["status"] == "unverified":
                goal["status"] = "unreachable"


def verify(model: Model, *, seconds=30, states=10_000, evaluations=100_000) -> dict:
    budget = Budget(seconds, states, evaluations)
    results = []
    for item in (*model.tables, *model.flows):
        result = {"id": item.id, "refs": item.refs, "status": "complete", "findings": [], "_seen": set()}
        try:
            if isinstance(item, Table):
                _check_table(item, result, budget)
            else:
                _check_flow(item, result, budget)
        except ExplorationLimit as error:
            result.update(status="partial", reason=str(error))
        del result["_seen"]
        results.append(result)
    return {"schema": RESULT_SCHEMA, "engine": "stdlib", "model_sha256": model.sha256,
            "document_sha256": model.document_sha256, "assumptions": model.assumptions,
            "status": "complete" if all(row["status"] == "complete" for row in results) else "partial",
            "states_discovered": budget.states, "evaluations": budget.evaluations, "results": results}
