# RE helpers (run from `work/re/`, except bp_tail.py)

Inputs: `work/re/eboot/text.bin` (EBOOT segment 0) and `work/re/all.txt`, the full disassembly:
`python -X utf8 $SKILL/scripts/disasm.py dis work/re/eboot/text.bin 0 300000 --arch mips --base 0 > work/re/all.txt`.

- `vm_handlers.py [--full]`: the script VM handlers (dispatch table 0x113FA8): ops per handler, operand reads,
  `pc += N` increments, calls.
- `vm_helpers.py ADDR..`: pc increments inside the helper functions the stub handlers call.
- `bp_tail.py [ISO]` (run from the repo root): PPSSPP debugger example: code breakpoint on the script buffer
  allocation, then read breakpoints on file trailers while pressing through the title menu. Found the checksum
  routine (docs/re/script.md).
