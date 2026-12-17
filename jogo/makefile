# O do SGDK, com o mapa de memoria e a montagem final nossos (ferramentas/cartucho.py), para passar dos 4 MB.
include $(GDK)/makefile.gen

$(OUT)/rom.out: $(OUT)/sega.o $(OUT)/cmd_ $(LIBMD) $(OUT)/cartucho.ld
	$(CC) -m68000 -B$(BIN) -n -T $(OUT)/cartucho.ld -nostdlib $(OUT)/sega.o @$(OUT)/cmd_ $(LIBMD) $(LIBGCC) -o $(OUT)/rom.out -Wl,--gc-sections,--no-check-sections -flto -flto=auto -ffat-lto-objects
	$(RM) $(OUT)/cmd_
	$(BIN)/objdump.exe -h $(OUT)/rom.out > $(OUT)/secoes.txt

padROM: $(OUT)/rom.bin
	python ferramentas/cartucho.py junta
