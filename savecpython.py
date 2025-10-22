#!/usr/bin/env python
# -*- coding: utf-8 -*-
from __future__ import print_function
import sys
import json
if sys.version_info < (3, 0):
    from urllib import urlencode
    from urllib2 import urlopen
else:
    from urllib.parse import urlencode
    from urllib.request import urlopen
from datetime import datetime
import optparse

#SPEEDURL = 'http://127.0.0.1:8000/'
SPEEDURL = 'https://speed.pypy.org/'

def save(project, options, results, executable, machine, testing=False):
    testparams = []
    #Parse data
    data = {}
    current_date = datetime.today()
        
    for b in results:
        bench_name = b[0]
        res_type = b[1]
        results = b[2]
        value = 0
        if res_type == "SimpleComparisonResult":
            if base:
                value = results['base_time']
            else:
                value = results['changed_time']
            if value is None:
                continue
            value = value[0]
        elif res_type == 'RawResult':
            if options.base:
                value = results['base_times']
            else:
                value = results['changed_times']
            if value is None or len(value) == 0:
                continue
            value = value[0]
        elif res_type == "ComparisonResult":
            if base:
                value = results['avg_base']
            else:
                value = results['avg_changed']
        else:
            print("ERROR: result type unknown " + b[1])
            return 1
        data = [{
            'commitid': str(options.revision),
            'project': project,
            'executable': executable,
            'benchmark': bench_name,
            'environment': machine,
            'result_value': value,
            'branch': options.branch,
        }]
        if res_type == "ComparisonResult":
            if base:
                data[0]['std_dev'] = results['std_base']
            else:
                data[0]['std_dev'] = results['std_changed']
        if testing: testparams.append(data)
        else: 
            result = send(data, options.host)
            if result != 0:
                print("error when sending data", data)
                break
    if testing: return testparams
    else: return 0
    
def send(data, speedurl):
    #save results
    params = urlencode({'json': json.dumps(data)}).encode()
    f = None
    response = "None"
    info = str(datetime.today()) + ": Saving result for " + data[0]['executable'] + " revision "
    info += str(data[0]['commitid']) + ", benchmark " + data[0]['benchmark']
    print(info)
    try:
        f = urlopen(speedurl + 'result/add/json/', data=params)
        response = f.read()
        f.close()
    except Exception as e:
        if hasattr(e, 'reason'):
            response = '\n  We failed to reach a server\n'
            response += '  Reason: ' + str(e.reason)
        elif hasattr(e, 'code'):
            response = '\n  The server couldn\'t fulfill the request\n'
            response += '  Error code: ' + str(e)
        else:
            response = str(e)
        print("Server (%s) response: %s\n" % (speedurl, response))
        if hasattr(e, 'fp'):
            print(e.fp.read(), "\n")
        return 1
    return 0

if __name__ == '__main__':
    usage = "Usage: %prog [options] <results.json>"
    parser = optparse.OptionParser(usage=usage)
    parser.add_option('-b', '--base', action='store_true',
                      help='take base values instead of modified')
    parser.add_option('--host', type=str, default=SPEEDURL,
                      help="codespeed instance, defaults to '%s'" % SPEEDURL)
    parser.add_option('--revision',
         help=('revision number (100 for cpython 2.6.2, 101 for 2.7.2, '
               '110 for cpython3.7.6, 120 for cpython3.11, '
               'edit admin interface "Revisions" to add more)'),
        type=int, default=100)
    parser.add_option('--branch', help="branch name (default or 3)", default='default')
    options, args = parser.parse_args(sys.argv)
    if options.host[-1] != '/':
        raise ValueError("host must end with '/'")
    if not options.host.startswith("http"):
        raise ValueError("host must start with 'http'")
    if len(args) != 2:
        print(parser.usage)
        sys.exit(1)
    results = json.load(open(args[1]))['results']
    save('cpython', options, results, 'cpython', 'benchmarker',
         testing=False)
