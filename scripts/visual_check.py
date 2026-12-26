"""Replay three caption comparisons on scikit-image v0.24.0 data."""
import argparse
import csv
from pathlib import Path

from PIL import Image

from app.vision import compare_captions
from model_setup import checksum


SAMPLES = {
    'astronaut': ('An astronaut', '88431cd9653ccd539741b555fb0a46b61558b301d4110412b5bc28b5e3ea6cb5'),
    'coffee': ('A cup of coffee', 'cc02f8ca188b167c775a7101b5d767d1e71792cf762c33d6fa15a4599b5a8de7'),
    'chelsea': ('A cat', '596aa1e7cb875eb79f437e310381d26b338a81c2da23439704a73c4651e8c4bb'),
}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('directory', type=Path, help='Folder containing the three PNG images')
    parser.add_argument('--out', type=Path, default=Path('evaluation/vision.csv'))
    args = parser.parse_args()
    captions = [caption for caption, _ in SAMPLES.values()]
    rows = []
    for stem, (caption, digest) in SAMPLES.items():
        file = args.directory / (stem + '.png')
        if checksum(file) != digest:
            raise ValueError(f'Check the input file and version for {file.name}')
        with Image.open(file) as image:
            result = compare_captions(image, captions)
        scores = [item['cosine'] for item in result['captions']]
        rows.append([file.name, caption, captions[scores.index(max(scores))], *scores])
    with args.out.open('w', encoding='utf8', newline='') as f:
        writer = csv.writer(f, lineterminator='\n')
        writer.writerow(['image', 'expected', 'highest', *captions])
        writer.writerows(rows)


if __name__ == '__main__':
    main()
