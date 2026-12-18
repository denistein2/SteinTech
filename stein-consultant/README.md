# Stein Consultant

Portal privado por convite para preparar sessões de consultoria em IA. O cliente responde ao diagnóstico e registra o aceite. O consultor revisa as respostas e libera um plano de 30 dias.

Versão local para homologação. Não publicada, sem dados reais nem segredos. Requer Python 3.12 e armazenamento persistente. Não é um site estático para enviar à pasta pública de uma hospedagem. O uso de e-mail corporativo é independente da hospedagem do servidor.

## Convite rápido

Em DEMO, entre no painel e escolha **Testar como cliente**. O botão cria um convite fictício, autentica um cliente de exemplo em sessão separada e preenche a ficha, mantendo os aceites em branco. Ao concluir, use **Voltar ao painel** para revisar o envio. Cada teste gera uma ficha em memória. Reiniciar o servidor apaga os dados de demonstração e muda a chave administrativa.

Para convites individuais, escolha data, hora de Brasília, modalidade e valores. O texto para 60 minutos e o saldo são calculados automaticamente. A opção de reutilizar o preço e a modalidade dura na aba até sair. O sinal recomeça em zero. Após gerar, copie a mensagem e a chave em separado. Não envie endereços locais a clientes externos. O portal não envia convites automaticamente.

Teste opcional do cálculo com Node.js 22 ou superior usando `node teste-convite.cjs`.

## Ensaio local

Na pasta do projeto, com ambiente virtual ativo, execute em Linux ou macOS

    python3 -m pip install -r requirements.txt
    python3 teste.py
    DEMO=1 python3 -m uvicorn app:app --host 127.0.0.1 --port 8765 --no-access-log

No PowerShell, depois de instalar as dependências com python -m pip install -r requirements.txt

    $env:DEMO = "1"
    python -m uvicorn app:app --host 127.0.0.1 --port 8765 --no-access-log

Abra http://127.0.0.1:8765/admin com a chave local mostrada no terminal. Use só dados fictícios. Gere convite e copie a chave exibida uma vez. Em janela privativa, abra http://127.0.0.1:8765/ e use o e-mail e a chave. Após o envio, volte ao painel e abra o convite. Revise e personalize o plano antes de liberar. O cliente entra de novo para ver o plano. A simulação usa memória temporária e não dispara e-mail.

## Configuração real, somente após revisão do responsável pela publicação

Não use DEMO=1. Variáveis de ambiente do processo, sem arquivo público ou segredos no Git.

- ORIGIN deve ser a origem HTTPS pública do portal sem barra final. Configure domínio, TLS e proxy para o serviço Python em um único processo. Restrinja o tamanho das requisições no proxy a 80 KB, filtre cabeçalhos de IP não confiáveis e proteja /admin com segunda barreira de identidade e MFA. Desative logs de conteúdo. Configure cookies, limites de acesso e backups em homologação antes da abertura.
- ADMIN_KEY deve ser exclusiva, gerada com python -c "import secrets;print(secrets.token_urlsafe(48))". DATA_KEY deve ser gerada separadamente com python -c "from cryptography.fernet import Fernet;print(Fernet.generate_key().decode())". Guarde ambas fora do repositório. Perder DATA_KEY impede ler os registros.
- DB_PATH é o caminho absoluto do banco SQLite em volume privado persistente. Use backups criptografados e teste restauração. Fichas, condições e planos são cifrados. IDs, vencimentos e estados de aviso ficam em claro.
- PROVIDER identifica o prestador, documento e endereço aplicáveis. CONTACT informa contato efetivo para suporte e privacidade. RETENTION descreve prazos reais por categoria e descarte. PROCESSORS informa operadores, localidade, compartilhamento e eventual transferência internacional. Revise o texto jurídico e o tratamento real antes de ativar. Confirme modalidade e dados do contrato em cada convite. Revise o resumo automático antes de gerar o convite.
- SMTP_HOST, SMTP_PORT (padrão 465 com TLS implícito), SMTP_USER, SMTP_PASS, MAIL_FROM e MAIL_TO devem vir do provedor e do responsável Stein. Sem credenciais completas o aviso fica como sem SMTP e pode ser reenviado manualmente no painel após configurar e reiniciar. Sem aviso, consulte o painel. O aviso não leva respostas nem chave. A entrega efetiva na caixa postal exige teste com endereço controlado. Não há disparo automático de proposta, lembrete ou cobrança.
- Inicialização com as variáveis reais no serviço privado pelo comando python -m uvicorn app:app --host 127.0.0.1 --port 8765 --workers 1 --no-access-log, atrás do proxy. Nunca publique a pasta do código nem o banco.

## Operação

O convite permite reentrada com chave privada e e-mail por sete dias. A sessão dura uma hora. A publicação do plano estende a validade para no mínimo 35 dias. Trocar a chave revoga sessões e inicia novo prazo de sete dias. Confirme a identidade antes de reemitir. O e-mail é identificador, não verificação de posse da caixa. Compartilhe a chave por outro canal. Não se trata de assinatura qualificada. O cliente deve salvar a cópia do aceite com a opção de impressão. Registrar revogação de convite comercial e cancelamento pelo contato informado e verificar a autorização antes de qualquer contato. Sem acesso para quem não pode contratar, o representante deve preencher a ficha ou coordenar o preenchimento com a equipe.

Os dados não são apagados pelo simples vencimento da chave. A retenção, a resposta a solicitações de titulares, o registro de revogação e a exclusão de cópias e backups são operacionais e manuais. A exclusão do item remove também o aceite e o plano. Preserve separadamente a documentação exigida. Não há recuperação automática de chaves, versionamento de alterações do plano nem edição de respostas já confirmadas. Para correção, confirme com o cliente, registre a retificação e emita novo convite quando necessário.

## Validação antes de publicar

Teste em navegador móvel e desktop, envio real de e-mail de homologação, correção antes do aceite, impressão, isolamento de empresas, revogação, expiração, atualização do plano, cancelamento, recuperação e restauração. Confira o nome do prestador e como devolver o sinal quando aplicável. Não use o primeiro cliente como teste de infraestrutura. Consulte o arquivo de aceite e plano incluído.
