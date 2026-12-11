# HANDOFF — STEIN-HDD-RECOVERY-001
Data: 2026-12-11 | Estado: backup finalizado; próximo HD ainda não conectado.

## Objetivo
Recuperar dados de HD de cliente com Windows 7 em loop de inicialização e inventariar outros oito HDs (cinco desktop, três notebook), preservando os dados.

## Equipamentos confirmados
- Origem: WD3200BPVT, 320.072.933.376 bytes, MBR/DOS, partição NTFS bootável; identificado como /dev/sdb na sessão de backup.
- Destino: WD10EZEX, 1 TB, partição /dev/sda4 NTFS montada em /mnt/backup durante a cópia; contém dados preexistentes. **NÃO FORMATAR**.
- Linux Mint Live USB: /dev/sdc na sessão. Os nomes /dev/sdX são voláteis; sempre reidentificar por modelo, serial e capacidade.
- Seriais completos e informações pessoais do cliente não são publicados neste repositório público.

## Evidência do backup
Comando executado:
```bash
sudo ddrescue -n /dev/sdb /mnt/backup/STEIN-RECOVERY-CLIENTE/cliente-windows7.img /mnt/backup/STEIN-RECOVERY-CLIENTE/cliente-windows7.map
```
Resultado: Finished; 320072 MB rescued; 100%; 0 read errors; 0 bad sectors; duração 2h16m56s.
`ls -lh`: imagem 299G; map 418 bytes; map.bak 484 bytes.
`fdisk -l imagem`: 320072933376 bytes; 625142448 setores; DOS/MBR; partição NTFS bootável iniciando setor 63, terminando 625121279.
`ddrescuelog -t map`: status finished; 100% rescued; 0 B non-tried, bad-sector, non-trimmed, non-scraped.
`sync` concluído; `sudo umount /mnt/backup` concluído sem erro.
Limite: ainda não houve comparação byte a byte/hash independente. Backup em apenas um HD antigo não constitui redundância.

## Diagnóstico do Windows 7
Loop após “Iniciando o Windows”; bootmgr, winload.exe, ntoskrnl.exe presentes; BCD com Windows 7, Recovery e ReadyDriver Plus. Sem minidumps identificados.
Registro SYSTEM: Current=3, Default=3, Failed=2, LastKnownGood=4; ControlSet003/004: msahci Start=3, pciide Start=0. Nenhuma edição de registro autorizada.
Inicialização em hardware diferente pode ser incompatibilidade de driver; não atribuir causa sem evidência.

## Próxima ação
1. Desligar o PC com `sudo poweroff`, retirar energia e trocar SATA apenas desligado.
2. Manter destino de backup de 1 TB desconectado e preservado.
3. Ligar Linux Mint e executar somente `lsblk -o NAME,SIZE,MODEL,SERIAL,TRAN` e `sudo smartctl --scan`.
4. Coletar SMART completo do disco correto (`sudo smartctl -a /dev/sdX`), conferir dados e classificar risco antes de testes longos ou escrita.
5. Não executar `mkfs`, `dd` de escrita, `badblocks -w`, `fsck` corretivo, `ntfsfix` ou restauração sem autorização explícita e identificação inequívoca do destino.
6. Selecionar disco de teste >= 320072933376 bytes, saudável e liberado para APAGAMENTO; restaurar imagem apenas após aprovação explícita.
7. Documentar cada HD por identificador, modelo, serial privado, capacidade, SMART, conteúdo e decisão.

## Fonte de fotos
Drive: pasta Recuperacao, 13 fotos de 2026-12-11:
https://drive.google.com/drive/folders/1HETVmHlXTD8yur8dUEbTe7WYon4wY7Xi
Rótulos ainda não examinados; não inventar modelos/capacidades.
