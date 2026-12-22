"""Shared visual convention for the study's comparison and search-history plots."""
MODELS = {'chatgpt': ('ChatGPT', '#0a777d'), 'claude': ('Claude', '#ac5d37')}
MARKERS = {'chatgpt': 'o', 'claude': 's'}
LINESTYLES = {'chatgpt': '-', 'claude': '-.'}
PUBLIC_COLOR = '#555b61'


def configure():
    import matplotlib.pyplot as plt
    plt.rcParams.update({'font.size': 10, 'axes.spines.top': False,
                         'axes.spines.right': False, 'axes.titleweight': 'medium',
                         'axes.labelcolor': '#243746', 'text.color': '#243746',
                         'legend.frameon': False, 'axes.prop_cycle': plt.cycler(color=[x[1] for x in MODELS.values()])})


def incumbent_series(points):
    """Best-so-far coordinates, coalescing records with the same timestamp."""
    from itertools import accumulate, groupby
    ordered=sorted(points,key=lambda p:p[0])
    if not ordered:raise ValueError('Expected at least one recorded point')
    combined=[(t,min(y for _,y in g)) for t,g in groupby(ordered,key=lambda p:p[0])]
    x,y=map(list,zip(*combined))
    return x,list(accumulate(y,min))


def model_step(ax, model, x, y, *, label=None, end=None, markers=True, **kwargs):
    """Right-continuous steps; any end extension uses a known recorded end time."""
    x, y = list(x), list(y)
    if not x or len(x) != len(y):
        raise ValueError('Expected paired, nonempty recorded coordinates')
    if any(a > b for a,b in zip(x,x[1:])):
        raise ValueError('Step coordinates must be ordered')
    mark = list(range(len(x)))
    if end is not None and end > x[-1]:
        x.append(end); y.append(y[-1])
    name, color = MODELS[model]
    options = dict(where='post', label=label or name, color=color,
                   linestyle=LINESTYLES[model], linewidth=1.65,
                   marker=MARKERS[model] if markers else None, markersize=3.0,
                   markevery=mark, markeredgewidth=.55)
    options.update(kwargs)
    return ax.step(x, y, **options)[0]


def public_best(ax, fitness):
    return ax.axhline(fitness, color=PUBLIC_COLOR, linestyle='--', linewidth=1.15,
                     label='Public best', zorder=1)


def warm_marker(ax, x, y, color, label='Warm start (first logged point)'):
    return ax.scatter([x], [y], marker='*', s=125, color=color,
                      edgecolor='#252525', linewidth=.65, zorder=6, label=label)


def style(ax):
    from matplotlib.ticker import ScalarFormatter
    ax.grid(alpha=.18)
    ax.spines[['top','right']].set_visible(False)
    if isinstance(ax.yaxis.get_major_formatter(), ScalarFormatter):
        ax.ticklabel_format(axis='y', style='plain', useOffset=False)


def legend(ax, **kwargs):
    handles, labels = ax.get_legend_handles_labels()
    unique = dict(zip(labels, handles))
    if unique: ax.legend(unique.values(), unique.keys(), fontsize=8, **kwargs)
