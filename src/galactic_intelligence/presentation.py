"""Read-only presentation helpers. No game data or network dependencies."""
from collections import Counter
from .industry import recipe_index, hourly
from .history import metrics


def history_points(history, snapshot, limit=24):
    """Bounded chronological view; variants are separate, not connected."""
    if history is None or snapshot is None:
        return []
    rows=[r for r in history.list(snapshot['campaign_guid']) if r['game_time']<=snapshot['game_seconds']]
    counts=Counter(r['game_time'] for r in rows)
    return [dict(id=r['id'],time=r['game_time'],value=metrics(history.get(r['id']))['combined'],variant=counts[r['game_time']]>1) for r in rows[-limit:]]


def dependency_graph(rows, recipes, root):
    """Derive exact edges from the already calculated plan, never invent recipes."""
    if not rows:return {},[]
    idx=recipe_index(recipes); by={r['ware']:r for r in rows}; depths={root['ware']:0}; edges=[]
    for row in rows: # chain returns topological consumer-before-input order
        w=row['ware']; n=row['modules']
        if n is None:continue
        recipe=root if w==root['ware'] else idx.get(w,{}).get(row['method'])
        if recipe is None:raise ValueError('Missing matched recipe: '+w)
        for child,rate in hourly(recipe)[1].items():
            if child not in by:raise ValueError('Missing input row: '+child)
            depths[child]=max(depths.get(child,0),depths[w]+1)
            edges.append((child,w,rate*n))
    return depths,edges
