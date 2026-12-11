"""Check the host-specific six-layer refutations after the 945 control's first two layers."""

from argparse import ArgumentParser
import json
from pathlib import Path

from check_common_merger_three import check_lrat
from common_endpoint_merger import SYMMETRIC_ROWS, WIDTH, full_words
from common_merger_host_cover import SORTERS, align, census, select
from preparation_image_cover import fastcore


DATA = Path(__file__).with_name('results')


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--checker', type=Path, required=True, help='path to the independent lrat-check executable')
    args = parser.parse_args()
    checker = args.checker.resolve()
    data = census()
    covered, hosts, _ = select(data, align(data, SYMMETRIC_ROWS))
    by_shape = {host['shape']: host for host in hosts}
    prefix = json.loads(SORTERS.read_text())['945'][:2]
    certificates = json.loads((DATA / 'common-merger-two-945-certs.json').read_text())
    checked_shapes = set()
    checked_cases = set()
    for record in certificates:
        shapes = set(record['shapes'])
        if not shapes or shapes & checked_shapes or not shapes <= by_shape.keys():
            raise ValueError('The certificate groups do not partition the selected host shapes')
        rows = record['rows']
        support = set(rows)
        if len(rows) != len(support) or any(not 0 <= row < 1 << WIDTH for row in support):
            raise ValueError('Malformed proof row support')
        cases = set()
        for shape in shapes:
            host = by_shape[shape]
            image = full_words(host['ordinary'])
            for layer in prefix:
                image = fastcore.apply_layer(WIDTH, image, layer)
            if not support <= image:
                raise ValueError(f'The proof rows are absent from projected shape {shape}')
            cases.update(host['cases'])
        check_lrat(checker, DATA / record['proof'], WIDTH, rows, record['cnf_sha256'],
                   depth=6, cosat=True)
        checked_shapes.update(shapes)
        checked_cases.update(cases)
        print(f'{record["proof"]} verified on {len(rows)} rows shared by {len(shapes)} images'
              f' reaching {len(cases)} starts.')
    if checked_shapes != by_shape.keys() or len(checked_cases) != covered:
        raise ValueError('The verified proof groups do not cover the full projected family')
    print(f'The fixed two-layer prefix has no six-layer ending on any of the {len(hosts)} images'
          f' covering {covered} starts.')


if __name__ == '__main__':
    main()
