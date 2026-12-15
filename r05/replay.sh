set -eo pipefail
mkdir -p results
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
python experiment.py "$1" "$2"
