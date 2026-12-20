"""Small, bounded evolutionary search independent of the genotype domain."""
from copy import deepcopy
import random
from time import monotonic


def evolve(founders, *, seed, generations, offspring, max_attempts,
           mutate, evaluate, identity, choose, rename, seconds=None,
           progress=None, checkpoint=None):
    """Single-parent mutations, frozen parent pools, elitist selection callback.

    Founders are (genome, evaluation) pairs already validated by the caller.
    Choose receives a pool of records and the requested population size,
    and returns the surviving records. A rejected mutation raises ValueError.
    No domain, renderer, filesystem or network dependencies are required.
    """
    size=len(founders)
    for name,value,lo,hi in (
        ("seed",seed,0,2147483647),("population",size,1,16),
        ("generations",generations,1,8),("offspring",offspring,1,16),
        ("max_attempts",max_attempts,1,256),
    ):
        if type(value) is not int or not lo<=value<=hi:
            raise ValueError(f"{name} outside [{lo},{hi}]")
    if size+offspring>32 or size+generations*offspring>128:
        raise ValueError("Population or archive budget exceeded")
    if seconds is not None and not 0<seconds<=120:
        raise ValueError("Seconds outside (0,120]")
    rng=random.Random(seed)
    start=monotonic()
    records=[]
    seen=set()
    attempted=set()
    history=[]
    rejected=[]
    attempts=0
    status="running"
    pending=None

    def record(genome,evaluation,generation,parent,mutation):
        ordinal=len(records)+1
        key=identity(genome)
        if key in seen:
            raise ValueError("Duplicate accepted genotype")
        genome=rename(deepcopy(genome),ordinal)
        if identity(genome)!=key:
            raise ValueError("Rename must preserve genotype identity")
        item=dict(id=ordinal,generation=generation,parent=parent,genotype=key,
                  mutation=mutation,genome=genome,evaluation=evaluation)
        records.append(item)
        seen.add(key)
        attempted.add(key)
        return item

    for genome,evaluation in founders:
        record(genome,evaluation,0,None,{"operation":"founder","origin":genome.get("name") if isinstance(genome,dict) else None})
    population=records[:]
    history.append(dict(generation=0,population=[p["id"] for p in population],
                        accepted=[],attempts=0,complete=True))

    def snapshot():
        return dict(version=1,seed=seed,status=status,attempts=attempts,
                    limits=dict(population=size,generations=generations,offspring=offspring,
                                max_attempts=max_attempts,seconds=seconds),
                    records=records,rejected=rejected,history=history,
                    population=[p["id"] for p in population],pending=pending)

    if checkpoint:
        checkpoint(snapshot())
    for generation in range(1,generations+1):
        children=[]
        pending=dict(generation=generation,accepted=[])
        start_attempts=attempts
        while len(children)<offspring:
            if attempts>=max_attempts:
                status="attempt_budget"
                break
            if seconds is not None and monotonic()-start>=seconds:
                status="time_budget"
                break
            parent=rng.choice(population)
            attempts+=1
            mutation=None
            reason=None
            try:
                genome,mutation=mutate(deepcopy(parent["genome"]),rng)
                key=identity(genome)
                if key in attempted:
                    raise ValueError("Previously attempted genotype")
                attempted.add(key)
                evaluation=evaluate(genome)
            except ValueError as exc:
                reason=str(exc)
                rejected.append(dict(generation=generation,parent=parent["id"],
                                     attempt=attempts,mutation=mutation,reason=reason))
            if reason is None:
                children.append(record(genome,evaluation,generation,parent["id"],mutation))
                pending["accepted"].append(children[-1]["id"])
            if progress:
                progress(generation,attempts,len(children),offspring,monotonic()-start,reason,
                         children[-1] if reason is None else None)
            if checkpoint:
                checkpoint(snapshot())
        if children:
            pool=population+children
            population=list(choose(pool,size))
            valid={p["id"] for p in pool}
            if len(population)!=size or len({p["id"] for p in population})!=size or not all(p["id"] in valid for p in population):
                raise ValueError("Selection callback returned invalid survivors")
        history.append(dict(generation=generation,population=[p["id"] for p in population],
                            accepted=[p["id"] for p in children],
                            attempts=attempts-start_attempts,complete=len(children)==offspring))
        pending=None
        if status=="running" and generation==generations:
            status="complete"
        if checkpoint:
            checkpoint(snapshot())
        if status!="running":
            break
    return snapshot()
