"""Spanish e-mail copy (tú, "e-mail" as in the app dictionary)."""

from emails.catalog import EmailContent, EmailKind, Locale

LOCALE = Locale(
    messages={
        EmailKind.VERIFY_EMAIL: EmailContent(
            subject="Confirma tu e-mail para Portfyl",
            preheader="Un clic y tu cuenta estará lista.",
            heading="Confirma tu e-mail",
            paragraphs=(
                "¡Te damos la bienvenida a Portfyl! Confirma **{email}** "
                "para terminar de configurar tu cuenta.",
            ),
            button="Confirmar e-mail",
            note="Si no has creado una cuenta de Portfyl, puedes ignorar este e-mail.",
            footer_reason="address",
        ),
        EmailKind.PASSWORD_RESET: EmailContent(
            subject="Restablece tu contraseña de Portfyl",
            preheader="Elige una nueva contraseña. El enlace funciona durante 1 hora.",
            heading="Restablece tu contraseña",
            paragraphs=(
                "Hemos recibido una solicitud para restablecer la contraseña de "
                "**{email}**. Elige una nueva con el botón de abajo. "
                "El enlace funciona durante 1 hora.",
            ),
            button="Elige una nueva contraseña",
            note="Si no lo has solicitado, puedes ignorar este e-mail. "
            "Tu contraseña seguirá siendo la misma.",
            footer_reason="address",
        ),
        EmailKind.PASSWORD_CHANGED: EmailContent(
            subject="Se ha cambiado tu contraseña de Portfyl",
            preheader="Si fuiste tú, no tienes que hacer nada más.",
            heading="Se ha cambiado tu contraseña",
            paragraphs=(
                "La contraseña de **{email}** se acaba de cambiar. Si fuiste tú, no tienes que hacer nada más.",
            ),
            facts=(("Cuándo", "{datetime}"),),
            button="No fui yo",
            note="Con el botón puedes restablecer la contraseña al instante. Si no funciona, escribe a support@portfyl.com.",
            footer_reason="account",
        ),
        EmailKind.ACCOUNT_DELETION_SCHEDULED: EmailContent(
            subject="Tu cuenta de Portfyl se eliminará el {date}",
            preheader="Hasta entonces puedes cambiar de opinión.",
            heading="La eliminación de la cuenta está programada",
            paragraphs=(
                "Nos pediste eliminar tu cuenta de Portfyl y todos sus datos. Puedes cambiar de opinión hasta la fecha indicada abajo.",
            ),
            facts=(("Cuenta", "{email}"), ("La eliminamos el", "{date}")),
            button="Conservar mi cuenta",
            note="Si no lo has solicitado tú, cancélala con el botón y cambia tu contraseña.",
            footer_reason="account",
        ),
        EmailKind.ACCOUNT_DELETED: EmailContent(
            subject="Tu cuenta de Portfyl se ha eliminado",
            preheader="El último e-mail sobre esta cuenta.",
            heading="Tu cuenta está eliminada",
            paragraphs=(
                "Hemos eliminado la cuenta **{email}** y sus datos, como pediste. Es el último e-mail que te enviamos sobre ella.",
                "Puedes volver y crear una nueva cuando quieras.",
            ),
            note="¿Dudas sobre esto? Escribe a support@portfyl.com.",
            footer_reason="account",
        ),
        EmailKind.NEW_SIGN_IN: EmailContent(
            subject="Nuevo inicio de sesión en tu cuenta de Portfyl",
            preheader="Si fuiste tú, no tienes que hacer nada más.",
            heading="Nuevo inicio de sesión en tu cuenta",
            paragraphs=("Hemos detectado un nuevo inicio de sesión en tu cuenta de Portfyl.",),
            facts=(
                ("Dispositivo", "{device}"),
                ("País", "{country}"),
                ("Cuándo", "{datetime}"),
            ),
            button="Revisar tus dispositivos",
            note="¿No fuiste tú? Restablece tu contraseña de inmediato y cierra la sesión en los demás dispositivos.",
            link="Restablecer mi contraseña",
            footer_reason="account",
        ),
        EmailKind.WITHDRAWAL_CONFIRMED: EmailContent(
            subject="Hemos recibido tu desistimiento del contrato con Portfyl",
            preheader="Tu suscripción está cancelada y tu pago se está reembolsando.",
            heading="Desistimiento confirmado",
            paragraphs=(
                "Hemos recibido tu desistimiento del contrato de suscripción **{plan}** de **{email}**. La suscripción queda cancelada y hemos pedido al proveedor de pagos que te reembolse el importe indicado abajo, es decir, todo lo que pagaste menos una parte proporcional por el tiempo que usaste la suscripción (apartado 6.3 de las condiciones).",
                "El dinero vuelve a tu método de pago original, normalmente en un plazo de 5 a 10 días hábiles. El proveedor de pagos envía su propio recibo. Tu espacio de trabajo se mantiene en el plan Free, salvo que lo hayas eliminado como parte del desistimiento.",
            ),
            facts=(("Contrato", "Portfyl {plan}"), ("Pedido realizado el", "{order_date}"), ("Desistimiento recibido", "{datetime}"), ("Reembolso", "{amount}"), ("Retenido por el tiempo de uso", "{retained}")),
            note="¿Preguntas? Escribe a support@portfyl.com.",
            footer_reason="account",
        ),
        EmailKind.PAYMENT_FAILED: EmailContent(
            subject="No se pudo cobrar tu pago de Portfyl",
            preheader="Actualiza tu método de pago para conservar tu plan {plan}.",
            heading="No pudimos cobrar tu método de pago",
            paragraphs=(
                "El último pago de tu plan **{plan}** de Portfyl no se completó. Tu plan sigue activo hasta el **{date}** mientras el proveedor de pagos lo intenta de nuevo.",
                "Para conservar tu plan, actualiza tu método de pago antes de esa fecha. Después, el espacio de trabajo pasará al plan Free. No se elimina nada.",
            ),
            button="Actualizar método de pago",
            note="¿Ya lo has arreglado? Entonces puedes ignorar este e-mail.",
            footer_reason="account",
        ),
    },
    footer_reasons={
        "account": "Recibes este e-mail porque trata sobre tu cuenta de Portfyl.",
        "address": "Recibes este e-mail porque alguien ha introducido esta dirección en Portfyl.",
    },
    footer_help="¿Necesitas ayuda? support@portfyl.com",
    unknown_device="Dispositivo desconocido",
    unknown_country="Desconocido",
    refund_full_amount="El importe total que pagaste",
    decimal_separator=",",
    months=(
        "enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre", "noviembre", "diciembre",
    ),
    date_pattern="{day} de {month} de {year}",
    datetime_pattern="{date}, {time} UTC",
)
