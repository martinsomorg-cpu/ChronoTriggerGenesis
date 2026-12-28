# O do SGDK, com o mapa de memoria e a montagem final nossos (ferramentas/cartucho.py), para passar dos 4 MB.
include $(GDK)/makefile.gen
# Mode 7 (src/m7): sem LTO, porque com ele o montador perde de que arquivo e cada variavel (ferramentas/m7_ld.py)
$(patsubst $(SRC)/m7/%.c,$(OUT)/$(SRC)/m7/%.o,$(wildcard $(SRC)/m7/*.c)): FLAGS += -fno-lto -Datrasos=m7_atrasos -Dbrilho=m7_brilho -Dcam_x=m7_cam_x -Dle_controle=m7_le_controle -Dquadro=m7_q_ -DSYS_doVBlankProcess=m7_espera -DPAL_fadeOut=m7_some

$(OUT)/rom.out: $(OUT)/sega.o $(OUT)/cmd_ $(LIBMD) $(OUT)/cartucho.ld
	$(CC) -m68000 -B$(BIN) -n -T $(OUT)/cartucho.ld -nostdlib $(OUT)/sega.o @$(OUT)/cmd_ $(LIBMD) $(LIBGCC) -o $(OUT)/rom.out -Wl,--gc-sections,--no-check-sections -flto -flto=auto -ffat-lto-objects
	$(RM) $(OUT)/cmd_
	$(BIN)/objdump.exe -h $(OUT)/rom.out > $(OUT)/secoes.txt

padROM: $(OUT)/rom.bin
	python ferramentas/cartucho.py junta
