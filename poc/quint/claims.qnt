module claims {
  pure val repos = Set("A", "B")
  pure val empty = Map("A" -> false, "B" -> false)
  pure val none = { target: "-", snapshot: empty, returned: false }
  var flags: str -> bool
  var selected: str
  var observation: { target: str, snapshot: str -> bool, returned: bool }

  action init = all { flags' = empty, selected' = "-", observation' = none }
  action change(r, b) = all {
    flags.get(r) != b,
    flags' = flags.set(r, b),
    selected' = selected,
    observation' = observation
  }
  action chooseTarget(r) = all {
    selected' = r, flags' = flags, observation' = none
  }
  action query(mutant) = all {
    selected != "-",
    flags' = flags, selected' = selected,
    observation' = { target: selected, snapshot: flags,
                     returned: flags.get(if (mutant) "A" else selected) }
  }
  action advance(mutant) = any {
    nondet r = repos.oneOf()
    nondet b = Bool.oneOf()
    change(r, b),
    nondet r = repos.oneOf()
    chooseTarget(r),
    query(mutant)
  }
  action step = advance(false)
  action faulty = advance(true)
  val r1 = if (observation.target == "-") true
           else observation.returned == observation.snapshot.get(observation.target)
  val d1 = observation.target == "B" and observation.snapshot.get("A")
           and not(observation.snapshot.get("B"))
  observation reachedD1 = d1
  run normalReplay = init.then(change("A", true)).then(chooseTarget("B"))
    .then(query(false)).expect(d1 and r1 and not(observation.returned))
  run mutantReplay = init.then(change("A", true)).then(chooseTarget("B"))
    .then(query(true)).expect(d1 and not(r1) and observation.returned)
}
