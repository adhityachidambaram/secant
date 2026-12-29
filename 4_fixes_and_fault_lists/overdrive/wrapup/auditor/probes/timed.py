import subprocess,sys,resource
p=subprocess.run(sys.argv[1:]); sys.stderr.write(f'\n{resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss}\n'); sys.exit(p.returncode)
