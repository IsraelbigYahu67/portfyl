"""Portuguese e-mail copy (formal address, European spelling as in the app dictionary)."""

from emails.catalog import EmailContent, EmailKind, EmailSection, Locale

LOCALE = Locale(
    messages={
        EmailKind.VERIFY_EMAIL: EmailContent(
            subject="Confirme o seu e-mail para o Portfyl",
            preheader="Basta um clique e a sua conta fica pronta.",
            heading="Confirme o seu e-mail",
            paragraphs=(
                "Damos-lhe as boas-vindas ao Portfyl! Confirme **{email}** "
                "para concluir a configuração da sua conta.",
            ),
            button="Confirmar e-mail",
            note="Se não criou uma conta no Portfyl, pode ignorar este e-mail.",
            footer_reason="address",
        ),
        EmailKind.PASSWORD_RESET: EmailContent(
            subject="Reponha a sua palavra-passe do Portfyl",
            preheader="Escolha uma nova palavra-passe. A ligação funciona durante 1 hora.",
            heading="Repor a palavra-passe",
            paragraphs=(
                "Recebemos um pedido para repor a palavra-passe de **{email}**. "
                "Escolha uma nova com o botão abaixo. "
                "A ligação funciona durante 1 hora.",
            ),
            button="Escolha uma nova palavra-passe",
            note="Se não fez este pedido, pode ignorar este e-mail. "
            "A sua palavra-passe mantém-se igual.",
            footer_reason="address",
        ),
        EmailKind.PASSWORD_CHANGED: EmailContent(
            subject="A sua palavra-passe do Portfyl foi alterada",
            preheader="Se foi você, não precisa de fazer mais nada.",
            heading="A sua palavra-passe foi alterada",
            paragraphs=(
                "A palavra-passe de **{email}** acabou de ser alterada. Se foi você, não precisa de fazer mais nada.",
            ),
            facts=(("Quando", "{datetime}"),),
            button="Não fui eu",
            note="O botão permite repor a palavra-passe de imediato. Se não funcionar, escreva para support@portfyl.com.",
            footer_reason="account",
        ),
        EmailKind.ACCOUNT_DELETION_SCHEDULED: EmailContent(
            subject="A sua conta Portfyl será eliminada a {date}",
            preheader="Até lá, pode mudar de ideias.",
            heading="A eliminação da conta está agendada",
            paragraphs=(
                "Pediu-nos para eliminar a sua conta Portfyl e todos os dados. Pode mudar de ideias até à data indicada abaixo.",
            ),
            facts=(("Conta", "{email}"), ("Data de eliminação", "{date}")),
            button="Manter a minha conta",
            note="Se não fez este pedido, cancele-o com o botão e altere a sua palavra-passe.",
            footer_reason="account",
        ),
        EmailKind.ACCOUNT_DELETED: EmailContent(
            subject="A sua conta Portfyl foi eliminada",
            preheader="O último e-mail sobre esta conta.",
            heading="A sua conta foi eliminada",
            paragraphs=(
                "Eliminámos a conta **{email}** e os respetivos dados, como pediu. Este é o último e-mail que lhe enviamos sobre o assunto.",
                "Pode voltar e criar uma nova quando quiser.",
            ),
            note="Tem dúvidas sobre isto? Escreva para support@portfyl.com.",
            footer_reason="account",
        ),
        EmailKind.NEW_SIGN_IN: EmailContent(
            subject="Novo início de sessão na sua conta Portfyl",
            preheader="Se foi você, não precisa de fazer mais nada.",
            heading="Novo início de sessão na sua conta",
            paragraphs=("Detetámos um novo início de sessão na sua conta Portfyl.",),
            facts=(
                ("Dispositivo", "{device}"),
                ("País", "{country}"),
                ("Quando", "{datetime}"),
            ),
            button="Rever os seus dispositivos",
            note="Não foi você? Reponha a palavra-passe de imediato e termine a sessão nos outros dispositivos.",
            link="Repor a minha palavra-passe",
            footer_reason="account",
        ),
        EmailKind.WITHDRAWAL_CONFIRMED: EmailContent(
            subject="Recebemos a sua desistência do contrato com a Portfyl",
            preheader="A sua subscrição foi cancelada e o pagamento está a ser reembolsado.",
            heading="Desistência confirmada",
            paragraphs=(
                "Recebemos a sua desistência do contrato de subscrição **{plan}** de **{email}**. A subscrição foi cancelada e pedimos ao prestador de pagamentos que lhe reembolse o valor indicado abaixo, ou seja, o valor total que pagou. Não retemos nada.",
                "O dinheiro regressa ao seu método de pagamento original, normalmente em 5 a 10 dias úteis. O prestador de pagamentos envia o seu próprio recibo. O seu espaço de trabalho mantém-se no plano Free, a menos que o tenha eliminado no âmbito da desistência.",
            ),
            facts=(("Contrato", "Portfyl {plan}"), ("Pedido feito em", "{order_date}"), ("Desistência recebida", "{datetime}"), ("Reembolso", "{amount}")),
            note="Dúvidas? Escreva para support@portfyl.com.",
            footer_reason="account",
        ),
        EmailKind.PAYMENT_FAILED: EmailContent(
            subject="O pagamento da Portfyl falhou",
            preheader="Atualize o método de pagamento para manter o plano {plan}.",
            heading="Não conseguimos cobrar o seu método de pagamento",
            paragraphs=(
                "O último pagamento do seu plano **{plan}** da Portfyl não foi concluído. O plano continua ativo até **{date}** enquanto o prestador de pagamentos tenta novamente.",
                "Para manter o plano, atualize o método de pagamento até essa data. Depois, o espaço de trabalho passa para o plano Free. Nada é eliminado.",
            ),
            button="Atualizar método de pagamento",
            note="Já resolveu? Então pode ignorar este e-mail.",
            footer_reason="account",
        ),
        EmailKind.SUBSCRIPTION_CONFIRMED: EmailContent(
            subject="Portfyl {plan}: confirmação do seu contrato",
            preheader="Preço, renovação, o botão de resolução e as condições num só local.",
            heading="O seu contrato está confirmado",
            paragraphs=(
                "Obrigado por subscrever o Portfyl **{plan}**. Este e-mail confirma o contrato "
                "de **{email}**. Enviamo-lo antes de as suas funcionalidades pagas serem ativadas.",
                "Conserve-o: contém o que a lei nos obriga a confirmar por escrito. O vendedor é "
                "Jakub Zoubek, Brusinková 1983, 252 28 Černošice, República Checa "
                "(support@portfyl.com{phone}). O recibo do pagamento é enviado em separado pelo nosso "
                "parceiro de pagamentos, a Link (Stripe), que cobra o pagamento.",
                "As condições de utilização na versão em vigor à data da sua encomenda seguem anexas a este e-mail em PDF, em inglês.",
            ),
            facts=(
                ("Contrato", "Portfyl {plan}"),
                ("Preço por mês, IVA incluído", "{price}"),
                ("Pedido feito em", "{datetime}"),
                ("Renovação", "Todos os meses, até cancelar"),
                ("Duração mínima", "Nenhuma"),
                ("Condições de utilização", "Versão {terms_version}"),
            ),
            sections=(
                EmailSection(
                    heading="Renovação e cancelamento",
                    paragraphs=(
                        "A subscrição renova-se automaticamente todos os meses ao mesmo preço até a "
                        "cancelar. Não há duração mínima. Pode cancelá-la a qualquer momento na "
                        "página Planos com o botão «Cancelar subscrição»; o cancelamento produz "
                        "efeitos no fim do mês que já pagou.",
                    ),
                ),
                EmailSection(
                    heading="O seu direito de livre resolução",
                    paragraphs=(
                        "Enquanto consumidor, pode resolver este contrato no prazo de 14 dias a contar "
                        "do pedido, sem indicar o motivo. O modo mais simples: abra a página Planos e "
                        "carregue no botão **«Resolver o contrato aqui»** no resumo «A sua "
                        "subscrição», na parte superior da página. O botão permanece aí durante todo o "
                        "prazo de resolução, mesmo que entretanto cancele a subscrição. Pode também "
                        "resolver o contrato por qualquer declaração inequívoca enviada para "
                        "support@portfyl.com, por exemplo com o formulário-modelo abaixo.",
                        "Pediu que a subscrição começasse de imediato. Se resolver o contrato nos 14 dias, "
                        "reembolsamos o valor total que pagou, sem reter nada, no seu método de pagamento "
                        "original sem demora injustificada e, o mais tardar, no prazo de 14 dias a contar da "
                        "receção da sua resolução.",
                        "Pode também exercer o seu direito de resolução do contrato online em {withdrawal_url}.",
                    ),
                ),
                EmailSection(
                    heading="O seu pedido de início imediato",
                    paragraphs=(
                        "Antes de pagar, pediu-nos expressamente que iniciássemos a subscrição de imediato. Se "
                        "resolver o contrato nos 14 dias, reembolsamos o valor total que pagou. Registámos este "
                        "pedido em **{consent_datetime}** (versão do texto {consent_version}).",
                    ),
                ),
                EmailSection(
                    heading="Formulário-modelo de resolução do contrato",
                    paragraphs=(
                        "Preencha e envie este formulário apenas se pretender resolver o contrato. A "
                        "sua utilização não é obrigatória.",
                    ),
                    lines=(
                        "À atenção de: Jakub Zoubek, Brusinková 1983, 252 28 Černošice, República "
                        "Checa, e-mail support@portfyl.com",
                        "Pelo presente, comunico que resolvo o meu contrato de prestação do seguinte "
                        "serviço: subscrição paga do serviço Portfyl (plano: {plan})",
                        "Encomendado em: {order_date}",
                        "Nome do consumidor: ……………",
                        "Endereço do consumidor: ……………",
                        "E-mail da conta Portfyl (opcional): {email}",
                        "Data: ……………",
                        "Assinatura do consumidor (apenas se o presente formulário for enviado em papel): ……………",
                    ),
                    boxed=True,
                ),
            ),
            button="Abrir a página Planos",
            note="A este contrato aplicam-se as condições de utilização na versão em vigor à data do "
            "seu pedido (versão {terms_version}). Dúvidas? Escreva para support@portfyl.com.",
            link="Ler as condições de utilização",
            footer_reason="account",
        ),
        EmailKind.SUBSCRIPTION_DOWNGRADED: EmailContent(
            subject="O seu plano da Portfyl passou para Free",
            preheader="O pagamento falhou. Os seus dados mantêm-se.",
            heading="O pagamento falhou e a conta passou para Free",
            paragraphs=(
                "O pagamento do seu plano **{plan}** da Portfyl não foi concluído, mesmo após as novas tentativas do prestador de pagamentos. O prazo de tolerância terminou em **{date}**, pelo que o espaço de trabalho de **{email}** está agora no plano Free.",
                "Os seus dados mantêm-se: carteiras, transações e importações não são eliminadas. Apenas as funcionalidades do plano pago ficam desativadas.",
                "Para recuperar o plano, escolha-o novamente na página Planos e pague com um método de pagamento que funcione.",
            ),
            button="Recuperar o plano",
            note="Dúvidas? Escreva para support@portfyl.com.",
            footer_reason="account",
        ),
        EmailKind.ACCOUNT_RESTRICTED: EmailContent(
            subject="A sua conta Portfyl foi restringida",
            preheader="Porque o fizemos e como pode contestar.",
            heading="A sua conta foi restringida",
            paragraphs=(
                "Em **{date}** bloqueámos a conta Portfyl **{email}**. Já não é possível iniciar "
                "sessão e as suas sessões ativas foram terminadas. Não eliminámos os seus dados por "
                "este motivo.",
                "**Factos e motivos:** {reason}",
                "**Fundamento jurídico:** cláusula 15.2 das condições de utilização, em conjunto com "
                "a cláusula 10 quando as regras de utilização tenham sido violadas, ou por uma "
                "necessidade de segurança ou legal. A decisão foi tomada por uma pessoa; não foi "
                "tomada por meios automatizados.",
            ),
            bullets=(
                "**Contestar a decisão:** escreva para support@portfyl.com e explique-nos porque "
                "considera que está errada. Analisamos todas as contestações e respondemos sem demora "
                "injustificada.",
                "**Outras vias:** pode também recorrer a uma entidade de resolução extrajudicial de "
                "litígios ou a um tribunal. Estas vias continuam abertas, seja qual for a nossa "
                "decisão.",
                "**Os seus dados:** pode pedir-nos uma exportação dos seus dados (cláusula 8.6 das "
                "condições).",
            ),
            note="Dúvidas? Escreva para support@portfyl.com.",
            footer_reason="account",
        ),
        EmailKind.WELCOME_TIPS: EmailContent(
            subject="Três dicas para começar com o Portfyl",
            preheader="Importação, alocação e dividendos em poucos minutos.",
            heading="Bem-vindo ao Portfyl",
            paragraphs=("Obrigado por se registar. Três pequenas dicas para tirar o máximo partido do Portfyl:",),
            bullets=(
                "**Importe o seu histórico.** Carregue uma exportação da sua corretora na página Importar. "
                "Vê uma pré-visualização antes de qualquer coisa ser guardada.",
                "**Verifique a sua alocação.** A página Alocação mostra como está dividida a sua carteira.",
                "**Acompanhe os seus dividendos.** A página Dividendos lista os que recebeu e os que estão por vir.",
            ),
            button="Abrir o Portfyl",
            note="Recebe este e-mail apenas porque escolheu receber dicas do Portfyl.",
            link="Cancelar a subscrição destes e-mails",
            footer_reason="lifecycle",
        ),
        EmailKind.IMPORT_NUDGE: EmailContent(
            subject="A sua carteira Portfyl continua vazia",
            preheader="Importar demora cerca de um minuto.",
            heading="Pronto para ver a sua carteira?",
            paragraphs=(
                "Registou-se há alguns dias, mas o seu espaço de trabalho ainda não tem transações. "
                "Importar demora cerca de um minuto: descarregue o seu histórico da sua corretora e "
                "carregue-o na página Importar. Vê uma pré-visualização antes de qualquer coisa ser guardada.",
                "Não tem um ficheiro à mão? Pode primeiro explorar com dados de demonstração.",
            ),
            button="Importar as minhas transações",
            note="Recebe este e-mail apenas porque escolheu receber dicas do Portfyl.",
            link="Cancelar a subscrição destes e-mails",
            footer_reason="lifecycle",
        ),
        EmailKind.TRIAL_ENDING: EmailContent(
            subject="O seu período de teste do Portfyl Pro termina em {date}",
            preheader="Escolha um plano para manter as funcionalidades Pro.",
            heading="O seu teste Pro está quase a terminar",
            paragraphs=(
                "O seu teste gratuito do Pro termina em **{date}**. Depois disso, o seu espaço de "
                "trabalho passa para o plano Free. Nada é eliminado.",
                "Para manter as funcionalidades Pro, escolha um plano antes dessa data. O teste não "
                "exige cartão, por isso não lhe será cobrado nada se não fizer nada.",
            ),
            button="Ver os planos",
            note="Recebe este e-mail apenas porque escolheu receber lembretes do Portfyl.",
            link="Cancelar a subscrição destes e-mails",
            footer_reason="lifecycle",
        ),
    },
    footer_reasons={
        "account": "Recebeu este e-mail porque diz respeito à sua conta Portfyl.",
        "address": "Recebeu este e-mail porque alguém introduziu este endereço no Portfyl.",
        "lifecycle": "Escolheu receber dicas e lembretes do Portfyl (Jakub Zoubek, Brusinková 1983, "
        "252 28 Černošice, República Checa). Pode deixar de os receber a qualquer momento através da ligação de cancelamento acima.",
    },
    footer_help="Precisa de ajuda? support@portfyl.com",
    unknown_device="Dispositivo desconhecido",
    unknown_country="Desconhecido",
    refund_full_amount="O valor total que pagou",
    phone_label="tel.",
    decimal_separator=",",
    months=(
        "janeiro", "fevereiro", "março", "abril", "maio", "junho", "julho", "agosto", "setembro", "outubro", "novembro", "dezembro",
    ),
    date_pattern="{day} de {month} de {year}",
    datetime_pattern="{date}, {time} UTC",
)
