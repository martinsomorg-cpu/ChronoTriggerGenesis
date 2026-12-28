// a musica continua de onde parou (retoma.c)
u32 retoma_quadro(void);                                              // quantos quadros da musica o motor ja tocou
void retoma_poe(const u8 *partitura, u16 n, const u8 *timbres);       // poe a musica carregada no quadro n e solta
// a conta pode andar antes, aos poucos, nas sobras de tempo, com outra musica tocando (memoria emprestada do monte)
bool retoma_comeca(u16 n);
bool retoma_falta(void);
void retoma_anda(const u8 *partitura, const u8 *timbres, u16 n);
void retoma_solta(void);
