"""Portuguese e-mail copy (formal address, European spelling as in the app dictionary)."""

from emails.catalog import EmailContent, EmailKind, Locale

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
                "Recebemos a sua desistência do contrato de subscrição **{plan}** de **{email}**. A subscrição foi cancelada e pedimos ao prestador de pagamentos que lhe reembolse o valor indicado abaixo, ou seja, tudo o que pagou menos uma parte proporcional ao tempo em que usou a subscrição (cláusula 6.3 das condições).",
                "O dinheiro regressa ao seu método de pagamento original, normalmente em 5 a 10 dias úteis. O prestador de pagamentos envia o seu próprio recibo. O seu espaço de trabalho mantém-se no plano Free, a menos que o tenha eliminado no âmbito da desistência.",
            ),
            facts=(("Contrato", "Portfyl {plan}"), ("Pedido feito em", "{order_date}"), ("Desistência recebida", "{datetime}"), ("Reembolso", "{amount}"), ("Retido pelo tempo de utilização", "{retained}")),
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
    },
    footer_reasons={
        "account": "Recebeu este e-mail porque diz respeito à sua conta Portfyl.",
        "address": "Recebeu este e-mail porque alguém introduziu este endereço no Portfyl.",
    },
    footer_help="Precisa de ajuda? support@portfyl.com",
    unknown_device="Dispositivo desconhecido",
    unknown_country="Desconhecido",
    refund_full_amount="O valor total que pagou",
    decimal_separator=",",
    months=(
        "janeiro", "fevereiro", "março", "abril", "maio", "junho", "julho", "agosto", "setembro", "outubro", "novembro", "dezembro",
    ),
    date_pattern="{day} de {month} de {year}",
    datetime_pattern="{date}, {time} UTC",
)
