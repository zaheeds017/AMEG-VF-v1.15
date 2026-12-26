"""Check the local detector against the existing language examples."""
import csv
from pathlib import Path
from app.studio import detect


def main():
    source = Path('evaluation/languages.csv')
    output = Path('evaluation/detection.csv')
    with source.open(encoding='utf8') as src, output.open('w',encoding='utf8',newline='') as dst:
        writer = csv.writer(dst,lineterminator='\n')
        writer.writerow(['example','expected','detected','ambiguous'])
        for i,row in enumerate(csv.DictReader(src),1):
            result = detect(row['input'])
            writer.writerow([i,row['language'],result['language'],result['ambiguous']])


if __name__ == '__main__':
    main()
