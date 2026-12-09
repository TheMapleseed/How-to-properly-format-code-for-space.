# Assembler Gates — Force NASA Asm Shapes

Use these gates alongside `tools/nasa_check.py` so assembly cannot quietly violate Power of 10 shapes.

## 1. Mechanical P10 check (required)

```bash
tools/nasa_check.py path/to/leaf.S
tools/nasa_check.py -r boot/ isr/
```

Engine: `tools/checkers/asm_p10.py` implementing [`power_of_10.md`](power_of_10.md).

## 2. Warnings as errors

```bash
# GNU ARM example
arm-none-eabi-gcc -c -Wall -Werror -Wa,--fatal-warnings \
  -Wa,-adhlns=leaf.lst \
  -o leaf.o leaf.S

# Clang integrated assembler
clang --target=arm-none-eabi -c -Wall -Werror \
  -o leaf.o leaf.S
```

Treat assembler warnings as release blockers ([`toolchain.md`](toolchain.md)).

## 3. Artifacts under configuration control

| Artifact | Why |
|----------|-----|
| Assembler listing (`.lst`) | Review every branch/bound |
| Linker map | Static stack/buffer sizes |
| Shared header / `.equ` | `MAX_*`, error codes match C |
| `nasa_check` JSON/log in CI | P10 shape gate |

## 4. CI sketch

```bash
git submodule update --init --recursive third_party/cobra  # if also checking C
tools/setup_cobra.sh                                      # optional for C
tools/nasa_check.py -r "${ASM_ROOT}" --strict
# then assemble with -Werror and archive listings
```

## 5. What these gates do *not* prove

- WCET numbers (still measure)
- Correct ISR priority / stack high-water (still test)
- DO-178C objectives (still process evidence)
