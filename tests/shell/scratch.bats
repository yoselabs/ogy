load common

setup() {
	real_just=$(command -v just) # before `hermetic` puts the stub `just` first
	hermetic
	export SCRATCH_ROOT="$BATS_TEST_TMPDIR/scratch"
}

@test "scratch creates and prints a fresh lane folder" {
	run "$real_just" --justfile "$ROOT/justfile" scratch lane-a
	[ "$status" -eq 0 ]
	[ "$output" = "$SCRATCH_ROOT/lane-a" ]
	[ -d "$SCRATCH_ROOT/lane-a" ]
}

@test "scratch refuses a lane folder that exists" {
	mkdir -p "$SCRATCH_ROOT/lane-a"
	run "$real_just" --justfile "$ROOT/justfile" scratch lane-a
	[ "$status" -eq 1 ]
	[[ "$output" == *exists* ]]
}

@test "scratch refuses a lane name that is a path" {
	run "$real_just" --justfile "$ROOT/justfile" scratch ../x
	[ "$status" -ne 0 ]
	[ ! -e "$SCRATCH_ROOT/../x" ]
}
