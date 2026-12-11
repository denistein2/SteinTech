# SKILL — STEIN-HDD-RECOVERY v1.0
Status: procedimento operacional proposto; requer aprovação humana antes de qualquer escrita.

## Missão
Diagnosticar, preservar, copiar, verificar e, quando autorizado, recuperar HDD/SSD de terceiros com rastreabilidade e mínima alteração do suporte original.

## Princípios inegociáveis
1. Preservação antes de reparo; sempre perguntar quem é o proprietário e confirmar autorização de acesso aos dados.
2. Identidade do dispositivo é modelo + serial + capacidade; nunca confiar apenas em /dev/sdX.
3. Discos de origem e backup permanecem somente leitura sempre que viável; desligar automount se necessário.
4. Comandos destrutivos exigem confirmação explícita, identificação de serial de origem/destino e declaração de perda de dados.
5. Não publicar números de série completos, nomes, documentos ou conteúdo de clientes em repositórios públicos.
6. SMART PASSED não garante saúde; clique, desconexões, erros I/O e setores pendentes indicam risco. Em falha física grave, interromper e considerar laboratório profissional.
7. Não confundir 100% no mapa ddrescue com verificação independente por hash ou redundância.

## Fluxo
### Gate A — Inventário sem escrita
```bash
lsblk -o NAME,SIZE,MODEL,SERIAL,TRAN,FSTYPE,MOUNTPOINTS
sudo smartctl --scan
sudo smartctl -a /dev/sdX
sudo fdisk -l /dev/sdX
```
Substituir sdX somente após conferência. Se disco não detectado, verificar cabo, energia, BIOS e adaptador; não insistir em energização repetida se houver sinais mecânicos.

### Gate B — Classificação
- VERDE: sem erros SMART críticos e sem sintomas; ainda não é prova de integridade.
- AMARELO: horas elevadas, erros de interface, histórico incerto; reduzir carga e priorizar cópia.
- VERMELHO: setores pendentes/uncorrectable, ruídos, desconexões, falhas de leitura; evitar testes de estresse e priorizar imagem ou laboratório.
Registrar evidências e limitações.

### Gate C — Imagem de preservação
Confirmar espaço livre, montagem de destino, permissões, origem e destino distintos, e inexistência de risco de sobrescrita.
```bash
sudo ddrescue -n /dev/sdX /mnt/backup/CASO/disco.img /mnt/backup/CASO/disco.map
```
Usar map para retomar; avaliar passes adicionais apenas se necessários e se o disco suportar. Jamais inverter origem/destino.

### Gate D — Verificação
```bash
sync
sudo ls -lh /mnt/backup/CASO/
sudo fdisk -l /mnt/backup/CASO/disco.img
sudo ddrescuelog -t /mnt/backup/CASO/disco.map
```
Conferir tamanho exato da imagem, cobertura e partições. Comparação integral com origem é opcional e pode sobrecarregar disco frágil. Criar cópia independente do backup quando dados críticos. `sudo umount /mnt/backup` antes de desconectar.

### Gate E — Recuperação
Preferir reparar cópia de trabalho, não origem nem imagem mestre. Para restaurar, destino deve ter capacidade em bytes >= imagem e estar expressamente liberado para apagamento. Obter aprovação explícita antes de qualquer escrita. Windows 7 está fora de suporte; testar boot em hardware original, quando possível, e avaliar migração.

## Registro obrigatório por disco
ID interno | data | modelo | serial (privado) | capacidade bytes | interface | SMART | sintomas | sistema de arquivos | dados existentes | imagem/map | verificação | decisão | autorização.

## Critérios de parada
Ruído mecânico anormal, falha de detecção intermitente, aquecimento excessivo, queda persistente de leitura, erro de identificação, backup insuficiente ou dúvida sobre titularidade/autorização.

## Caso de referência
STEIN-HDD-RECOVERY-001: HD WD3200BPVT 320 GB, imagem 100% por ddrescue sem erros, mapa finalizado, destino WD10EZEX desmontado; comparação independente pendente. Ver handoff no mesmo diretório.
