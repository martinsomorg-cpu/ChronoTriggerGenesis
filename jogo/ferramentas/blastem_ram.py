"""Joga a ROM no BlastEm (a copia de teste em out/blastem) e le a RAM do jogo direto da memoria do programa.
Assim da para apertar botoes no momento certo do jogo, e nao por segundos (a abertura varia de tempo).
Uso como modulo: b = BlastEm(); b.ate(lambda: b.var("cena_atual") == 2); b.aperta("START"); b.foto("nome")
Fotos: tecla P do BlastEm, arquivo .ppm em out/fotos_blastem (copiado para o nome pedido, em .png)."""
import ctypes as C, ctypes.wintypes as W, os, re, subprocess, sys, time, shutil
from pathlib import Path
RAIZ = Path(__file__).resolve().parent.parent
PASTA = RAIZ / "out/blastem"; FOTOS = RAIZ / "out/fotos_blastem"
k32, u32 = C.windll.kernel32, C.windll.user32
TECLA = dict(A=0x41, B=0x53, C=0x44, X=0x51, Y=0x57, Z=0x45, MODE=0x46, START=0x0D,
             UP=0x26, DOWN=0x28, LEFT=0x25, RIGHT=0x27, FOTO=0x50)

class MBI(C.Structure):
    _fields_ = [("Base", C.c_void_p), ("AllocBase", C.c_void_p), ("AllocProtect", W.DWORD), ("PartitionId", W.WORD),
                ("Size", C.c_size_t), ("State", W.DWORD), ("Protect", W.DWORD), ("Type", W.DWORD)]
k32.VirtualQueryEx.argtypes = [W.HANDLE, C.c_void_p, C.POINTER(MBI), C.c_size_t]; k32.VirtualQueryEx.restype = C.c_size_t
k32.ReadProcessMemory.argtypes = [W.HANDLE, C.c_void_p, C.c_void_p, C.c_size_t, C.POINTER(C.c_size_t)]
k32.OpenProcess.restype = W.HANDLE
u32.PostMessageW.argtypes = [W.HWND, W.UINT, W.WPARAM, W.LPARAM]

def janela_do(pid):
    achou = []
    @C.WINFUNCTYPE(W.BOOL, W.HWND, W.LPARAM)
    def cb(h, _):
        p = W.DWORD(); u32.GetWindowThreadProcessId(h, C.byref(p))
        if p.value == pid and u32.IsWindowVisible(h): achou.append(h)
        return True
    u32.EnumWindows(cb, 0)
    return achou[0] if achou else None

def outras_janelas(pid, menos):
    achou = []
    @C.WINFUNCTYPE(W.BOOL, W.HWND, W.LPARAM)
    def cb(h, _):
        p = W.DWORD(); u32.GetWindowThreadProcessId(h, C.byref(p))
        if p.value == pid and h != menos and u32.IsWindowVisible(h): achou.append(h)
        return True
    u32.EnumWindows(cb, 0)
    return achou

class BlastEm:
    def __init__(self, rom=RAIZ / "out/rom_everdrive.bin", w=640, h=480, som=None):
        if not PASTA.exists():
            subprocess.run(["powershell", "-NoProfile", "-File", str(RAIZ / "ferramentas/blastem.ps1"), "-rom", str(rom),
                            "-saida", str(RAIZ / "out/bl_prep"), "-tempos", "1"], check=False)
        FOTOS.mkdir(parents=True, exist_ok=True)
        rom = Path(rom).resolve(); self.rom = rom.read_bytes()
        txt = (RAIZ / "out/symbol.txt").read_text()
        self.simb = {m[2]: int(m[1], 16) & 0xFFFF for m in re.finditer(r"^([0-9a-f]+) \w (\w+)", txt, re.M)}
        env = dict(os.environ)
        if som: env.update(SDL_AUDIODRIVER="disk", SDL_DISKAUDIOFILE=str(som))
        self.p = subprocess.Popen([str(PASTA / "blastem.exe"), str(rom), str(w), str(h)], cwd=str(PASTA), env=env,
                                  stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        self.h = k32.OpenProcess(0x0410, False, self.p.pid)       # leitura da memoria + consulta
        t = time.time()
        while not (hw := janela_do(self.p.pid)):
            if time.time() - t > 20: raise RuntimeError("BlastEm sem janela")
            time.sleep(0.1)
        self.hw = hw; self.ram = None
        while self.ram is None:
            if time.time() - t > 30: raise RuntimeError("RAM do jogo nao achada")
            time.sleep(0.3); self.ram = self._acha_ram()

    def _assinatura(self):
        txt = (RAIZ / "out/symbol.txt").read_text()     # _stext e _sdata: o SGDK copia os dados iniciais para o comeco da RAM
        st = int(re.search(r"^([0-9a-f]+) \w _stext$", txt, re.M)[1], 16); n = min(0x60, int(re.search(r"^([0-9a-f]+) \w _sdata$", txt, re.M)[1], 16))
        d = self.rom[st:st + n]
        return bytes(b for i in range(0, n, 2) for b in (d[i + 1], d[i]))   # BlastEm guarda palavras de 16 bits (bytes trocados)

    def _acha_ram(self):
        sig = self._assinatura()[:32]; a = 0; m = MBI(); cand = []
        while k32.VirtualQueryEx(self.h, a, C.byref(m), C.sizeof(m)):
            if m.State == 0x1000 and m.Protect in (0x04, 0x40) and m.Size >= 0x10000:
                b = self._le(m.Base, m.Size)
                if b:
                    i = b.find(sig)
                    while i >= 0:
                        if i % 2 == 0 and i + 0x10000 <= len(b): cand.append(m.Base + i)
                        i = b.find(sig, i + 1)
            a = (m.Base or 0) + m.Size
        if len(cand) == 1: return cand[0]
        for c in cand:                      # mais de um: fica com o que tem o contador de quadros andando
            v = self._u16(c, self.simb["vtimer"] + 2) if "vtimer" in self.simb else 0
            time.sleep(0.1)
            if self._u16(c, self.simb.get("vtimer", 0) + 2) != v: return c
        return None

    def _le(self, end, n):
        b = C.create_string_buffer(n); lido = C.c_size_t()
        if not k32.ReadProcessMemory(self.h, C.c_void_p(end), b, n, C.byref(lido)): return None
        return b.raw[:lido.value]

    def _u16(self, base, a):
        b = self._le(base + (a & 0xFFFE), 2)
        return b[0] | b[1] << 8

    def u8(self, a): return self._le(self.ram + (a ^ 1), 1)[0]
    def u16(self, a): return self._u16(self.ram, a)
    def u32(self, a): return self.u16(a) << 16 | self.u16(a + 2)
    def s16(self, a): v = self.u16(a); return v - 65536 if v > 32767 else v
    def var(self, n, f=None): return (f or BlastEm.u16)(self, self.simb[n])
    def bloco(self, a, n):
        b = self._le(self.ram + a, n + (n & 1))
        return bytes(x for i in range(0, len(b), 2) for x in (b[i + 1], b[i]))[:n]

    def tecla(self, nome, baixo):
        v = TECLA[nome]; s = u32.MapVirtualKeyW(v, 0)
        l = 1 | s << 16 | (1 << 24 if 0x25 <= v <= 0x28 else 0) | (0 if baixo else 0xC0000000)
        u32.PostMessageW(self.hw, 0x100 if baixo else 0x101, v, l)

    def aperta(self, nome, s=0.08):
        self.tecla(nome, True); time.sleep(s); self.tecla(nome, False)

    def ate(self, cond, limite=120, passo=0.005):
        t = time.time()
        while not cond():
            if time.time() - t > limite: raise TimeoutError("condicao nao chegou")
            time.sleep(passo)

    def quadros(self, n):                  # espera n quadros do jogo (vtimer do SGDK)
        v0 = self.var("vtimer", BlastEm.u32); self.ate(lambda: self.var("vtimer", BlastEm.u32) - v0 >= n)

    def foto(self, nome):
        antes = set(FOTOS.glob("*.ppm")); self.aperta("FOTO")
        t = time.time()
        while time.time() - t < 3:
            novo = set(FOTOS.glob("*.ppm")) - antes
            for h in outras_janelas(self.p.pid, self.hw):          # aviso que o BlastEm abre as vezes: fecha
                u32.PostMessageW(h, 0x111, 2, 0); u32.PostMessageW(h, 0x111, 1, 0)
            if novo:
                f = novo.pop(); from PIL import Image
                for _ in range(100):
                    try:
                        time.sleep(0.05); im = Image.open(f); im.load(); break
                    except Exception: pass
                d = RAIZ / "out" / (nome + ".png"); im.save(d); f.unlink(); return d
            time.sleep(0.03)
        return None

    def fecha(self):
        self.p.kill(); k32.CloseHandle(self.h)

if __name__ == "__main__":
    b = BlastEm(); print("RAM em", hex(b.ram), "cena", b.var("cena_atual"), "fita", b.var("fita_quadro")); b.quadros(60)
    print("fita", b.var("fita_quadro")); b.fecha()
