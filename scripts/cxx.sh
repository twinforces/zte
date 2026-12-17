# Source this. Sets CXX to clang++ or g++.
if [ -z "${CXX:-}" ]; then
	if command -v clang++ >/dev/null 2>&1; then
		CXX=clang++
	elif command -v g++ >/dev/null 2>&1; then
		CXX=g++
	else
		echo "need clang++ or g++" >&2
		return 1 2>/dev/null || exit 1
	fi
fi
export CXX
