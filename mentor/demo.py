"""Run from repository root: python3 -m mentor.demo crm|erp|skills"""
import argparse
import hashlib
import json
from contextlib import closing
from crm.store import CRM
from erp.ledger import Ledger
from skills.catalog import validate


def run(module):
    if module == 'crm':
        with closing(CRM(':memory:')) as crm:
            crm.add_contact('C1', 'Demo')
            crm.record('R1','C1','Follow up Friday')
            result = crm.history('C1')
            expected = [('R1', 'Follow up Friday')]
    elif module == 'erp':
        with closing(Ledger(':memory:')) as book:
            try:
                book.post('bad',[('A',5000),('B',-4900)])
            except ValueError:
                if book.balances():
                    raise RuntimeError('Partial write')
            else:
                raise RuntimeError('Unbalanced posting accepted')
            book.post('ok',[('A',5000),('B',-5000)])
            result = book.balances()
            expected = {'A':5000,'B':-5000}
    elif module == 'skills':
        payload = validate({'kind':'sha256','text':'abc'})
        result = hashlib.sha256(payload['text'].encode()).hexdigest()
        expected = 'ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad'
    else:
        raise ValueError('Unknown module')
    if result != expected:
        raise RuntimeError('Unexpected demo result')
    return {'module':module,'synthetic':True,'result':result,'demo_passed':True}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('module', choices=['crm','erp','skills'])
    print(json.dumps(run(parser.parse_args().module)))
