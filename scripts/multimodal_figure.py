"""Make the language and picture checks figure from the saved CSV files."""
import csv
from pathlib import Path

import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap


def rows(stem):
    with Path('evaluation', stem + '.csv').open(encoding='utf8') as f:
        return list(csv.DictReader(f))


def plot():
    tests, images = rows('languages'), rows('vision')
    labels = ['Supported', 'Refuted']
    fig, (left, right) = plt.subplots(1, 2, figsize=(9, 3.1))
    fig.subplots_adjust(left=.115, right=.975, wspace=.5, top=.73, bottom=.19)
    navy, green, amber = '#162D49', '#12695e', '#f2bc66'
    fig.text(.02, .9, 'A    Verdicts by expected label', weight='bold', color=navy, size=13)
    fig.text(.565, .9, 'B    Image and caption similarity', weight='bold', color=navy, size=13)
    fig.text(.02, .798, 'Two statements in 16 languages, including English', size=10)
    fig.text(.565, .798, 'CLIP cosine for three candidate captions', size=10)
    for i, expected in enumerate(labels):
        selected = [r for r in tests if r['expected'] == expected]
        offset = 0
        for outcome, color in zip([expected, 'Uncertain', labels[1-i]], [green, amber, '#923545']):
            count = sum(r['observed'] == outcome for r in selected)
            if count:
                left.barh(i, count, left=offset, color=color, height=.55)
                left.text(offset+count/2, i, str(count), ha='center', va='center',
                          color=navy if color==amber else 'white', weight='bold')
                offset += count
    left.set_yticks([0, 1], labels)
    left.set_xticks(range(0, 17, 4))
    left.set_xlim(0, 16)
    left.invert_yaxis()
    fig.text(.115, .035, '■  Matched', color=green, weight='bold')
    fig.text(.25, .035, '■  Uncertain', color='#97540a', weight='bold')
    keys = list(images[0])[3:]
    scores = [[float(row[key]) for key in keys] for row in images]
    right.imshow(scores, aspect='auto', cmap=LinearSegmentedColormap.from_list('match',['#eef5f6',green]),
                 vmin=.15, vmax=.30)
    for i, row in enumerate(scores):
        for j, value in enumerate(row):
            right.text(j, i, f'{value:.3f}', color='white' if value>.236 else navy,
                       ha='center', va='center', weight='bold' if value==max(row) else 'normal')
    for setter in [right.set_yticks, right.set_xticks]:
        setter(range(3), ['Astronaut', 'Coffee', 'Cat'])
    for ax in (left, right):
        ax.spines[:].set_visible(False)
        ax.tick_params(length=0, pad=6, colors=navy)
    fig.text(.625, .035, 'Rows are photos. Columns are captions.', color=navy, size=9)
    for ext in ['pdf','png']:
        fig.savefig('figures/multimodal.'+ext, dpi=220)


if __name__=='__main__':
    plot()
