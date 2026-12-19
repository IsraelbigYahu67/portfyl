"""Spanish e-mail copy (tú, "e-mail" as in the app dictionary)."""

from emails.catalog import EmailContent, EmailKind, EmailSection, Locale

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
                "Hemos recibido tu desistimiento del contrato de suscripción **{plan}** de **{email}**. La suscripción queda cancelada y hemos pedido al proveedor de pagos que te reembolse el importe indicado abajo, es decir, el importe completo que pagaste. No retenemos nada.",
                "El dinero vuelve a tu método de pago original, normalmente en un plazo de 5 a 10 días hábiles. El proveedor de pagos envía su propio recibo. Tu espacio de trabajo se mantiene en el plan Free, salvo que lo hayas eliminado como parte del desistimiento.",
            ),
            facts=(("Contrato", "Portfyl {plan}"), ("Pedido realizado el", "{order_date}"), ("Desistimiento recibido", "{datetime}"), ("Reembolso", "{amount}")),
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
        EmailKind.SUBSCRIPTION_CONFIRMED: EmailContent(
            subject="Portfyl {plan}: confirmación de tu contrato",
            preheader="Precio, renovación, el botón de desistimiento y las condiciones en un solo lugar.",
            heading="Tu contrato está confirmado",
            paragraphs=(
                "Gracias por suscribirte a Portfyl **{plan}**. Este e-mail confirma el contrato "
                "de **{email}**. Lo enviamos antes de que se activen tus funciones de pago.",
                "Consérvalo: contiene lo que la ley nos obliga a confirmar por escrito. El vendedor es "
                "Jakub Zoubek, Brusinková 1983, 252 28 Černošice, República Checa "
                "(support@portfyl.com{phone}). El recibo del pago te lo envía por separado nuestro socio de "
                "pagos, Link (Stripe), que cobra el pago.",
                "Las condiciones de uso en la versión vigente en el momento de tu pedido se adjuntan a este e-mail en PDF, en inglés.",
            ),
            facts=(
                ("Contrato", "Portfyl {plan}"),
                ("Precio al mes, IVA incluido", "{price}"),
                ("Pedido realizado el", "{datetime}"),
                ("Renovación", "Cada mes, hasta que canceles"),
                ("Duración mínima", "Ninguna"),
                ("Condiciones del servicio", "Versión {terms_version}"),
            ),
            sections=(
                EmailSection(
                    heading="Renovación y cancelación",
                    paragraphs=(
                        "La suscripción se renueva automáticamente cada mes al mismo precio hasta que "
                        "la canceles. No hay duración mínima. Puedes cancelarla en cualquier momento "
                        "en la página Planes con el botón «Cancelar suscripción»; la cancelación "
                        "surte efecto al final del mes que ya has pagado.",
                    ),
                ),
                EmailSection(
                    heading="Tu derecho de desistimiento",
                    paragraphs=(
                        "Como consumidor puedes desistir de este contrato en un plazo de 14 días desde "
                        "el pedido, sin necesidad de indicar el motivo. Lo más sencillo: abre la página "
                        "Planes y pulsa el botón **«Desistir del contrato aquí»** en el resumen «Tu "
                        "suscripción», en la parte superior de la página. Permanece ahí durante todo el "
                        "plazo de desistimiento, incluso si mientras tanto cancelas la suscripción. "
                        "También puedes desistir mediante cualquier declaración inequívoca enviada a "
                        "support@portfyl.com, por ejemplo con el modelo de formulario que figura más "
                        "abajo.",
                        "Has pedido que la suscripción empiece de inmediato. Si desistes dentro de los 14 días, "
                        "te reembolsaremos el importe completo que pagaste, sin retener nada, en tu método de "
                        "pago original sin demora indebida y, como máximo, en un plazo de 14 días desde que "
                        "recibamos tu desistimiento.",
                        "También puedes ejercer tu derecho de desistimiento en línea en {withdrawal_url}.",
                    ),
                ),
                EmailSection(
                    heading="Tu solicitud de inicio inmediato",
                    paragraphs=(
                        "Antes de pagar, nos pediste expresamente que iniciáramos la suscripción de inmediato. "
                        "Si desistes dentro de los 14 días, te reembolsamos el importe completo que pagaste. "
                        "Registramos esta solicitud el **{consent_datetime}** (versión del texto "
                        "{consent_version}).",
                    ),
                ),
                EmailSection(
                    heading="Modelo de formulario de desistimiento",
                    paragraphs=(
                        "Rellena y envía este formulario únicamente si deseas desistir del contrato. "
                        "Su uso no es obligatorio.",
                    ),
                    lines=(
                        "A la atención de: Jakub Zoubek, Brusinková 1983, 252 28 Černošice, República "
                        "Checa, e-mail support@portfyl.com",
                        "Por la presente le comunico que desisto de mi contrato de prestación del "
                        "siguiente servicio: suscripción de pago al servicio Portfyl (plan: {plan})",
                        "Pedido realizado el: {order_date}",
                        "Nombre del consumidor: ……………",
                        "Domicilio del consumidor: ……………",
                        "E-mail de la cuenta de Portfyl (opcional): {email}",
                        "Fecha: ……………",
                        "Firma del consumidor (solo si el presente formulario se presenta en papel): ……………",
                    ),
                    boxed=True,
                ),
            ),
            button="Abrir la página Planes",
            note="A este contrato se aplican las condiciones del servicio en la versión vigente en el "
            "momento de tu pedido (versión {terms_version}). ¿Dudas? Escribe a support@portfyl.com.",
            link="Leer las condiciones del servicio",
            footer_reason="account",
        ),
        EmailKind.SUBSCRIPTION_DOWNGRADED: EmailContent(
            subject="Tu plan de Portfyl ha pasado a Free",
            preheader="El pago falló. Tus datos se conservan.",
            heading="El pago falló y la cuenta ha pasado a Free",
            paragraphs=(
                "El pago de tu plan **{plan}** de Portfyl no se completó ni siquiera tras los reintentos del proveedor de pagos. El plazo de gracia terminó el **{date}**, así que el espacio de trabajo de **{email}** está ahora en el plan Free.",
                "Tus datos se conservan: carteras, transacciones e importaciones no se eliminan. Solo se desactivan las funciones del plan de pago.",
                "Para recuperar tu plan, elígelo de nuevo en la página Planes y paga con un método de pago que funcione.",
            ),
            button="Recuperar mi plan",
            note="¿Preguntas? Escribe a support@portfyl.com.",
            footer_reason="account",
        ),
        EmailKind.ACCOUNT_RESTRICTED: EmailContent(
            subject="Tu cuenta de Portfyl ha sido restringida",
            preheader="Por qué lo hemos hecho y cómo puedes oponerte.",
            heading="Tu cuenta ha sido restringida",
            paragraphs=(
                "El **{date}** bloqueamos la cuenta de Portfyl **{email}**. Ya no puedes iniciar "
                "sesión y tus sesiones activas se han cerrado. No hemos eliminado tus datos por ello.",
                "**Hechos y motivos:** {reason}",
                "**Fundamento jurídico:** apartado 15.2 de las condiciones del servicio, junto con el "
                "apartado 10 cuando se hayan incumplido las normas de uso, o por una necesidad de "
                "seguridad o legal. La decisión la tomó una persona; no se adoptó por medios "
                "automatizados.",
            ),
            bullets=(
                "**Oponerte a la decisión:** escribe a support@portfyl.com y explícanos por qué crees "
                "que es errónea. Estudiamos cada objeción y respondemos sin demora indebida.",
                "**Otras vías:** también puedes acudir a un organismo de resolución extrajudicial de "
                "litigios o a un tribunal. Estas vías siguen abiertas para ti, decidamos lo que "
                "decidamos.",
                "**Tus datos:** puedes pedirnos una exportación de tus datos (apartado 8.6 de las "
                "condiciones).",
            ),
            note="¿Dudas? Escribe a support@portfyl.com.",
            footer_reason="account",
        ),
        EmailKind.WELCOME_TIPS: EmailContent(
            subject="Tres consejos para empezar con Portfyl",
            preheader="Importación, asignación y dividendos en pocos minutos.",
            heading="Te damos la bienvenida a Portfyl",
            paragraphs=("Gracias por registrarte. Tres pequeños consejos para sacar el máximo partido a Portfyl:",),
            bullets=(
                "**Importa tu historial.** En la página Importar, sube una exportación de tu bróker. "
                "Verás una vista previa antes de que se guarde nada.",
                "**Revisa tu asignación.** La página Asignación muestra cómo está repartida tu cartera.",
                "**Sigue tus dividendos.** La página Dividendos enumera lo que has recibido y lo que está por llegar.",
            ),
            button="Abrir Portfyl",
            note="Recibes este e-mail solo porque elegiste recibir consejos de Portfyl.",
            link="Cancelar la suscripción a estos e-mails",
            footer_reason="lifecycle",
        ),
        EmailKind.IMPORT_NUDGE: EmailContent(
            subject="Tu cartera de Portfyl sigue vacía",
            preheader="Importar lleva aproximadamente un minuto.",
            heading="¿Listo para ver tu cartera?",
            paragraphs=(
                "Te registraste hace unos días, pero tu espacio de trabajo todavía no tiene ninguna "
                "transacción. Importar lleva aproximadamente un minuto: descarga tu historial de tu "
                "bróker y súbelo en la página Importar. Verás una vista previa antes de que se guarde nada.",
                "¿No tienes un archivo a mano? Puedes echar un vistazo primero con datos de demostración.",
            ),
            button="Importar mis transacciones",
            note="Recibes este e-mail solo porque elegiste recibir consejos de Portfyl.",
            link="Cancelar la suscripción a estos e-mails",
            footer_reason="lifecycle",
        ),
        EmailKind.TRIAL_ENDING: EmailContent(
            subject="Tu prueba de Portfyl Pro termina el {date}",
            preheader="Elige un plan para conservar las funciones Pro.",
            heading="Tu prueba de Pro termina pronto",
            paragraphs=(
                "Tu prueba gratuita de Pro termina el **{date}**. Después, tu espacio de trabajo pasará "
                "al plan Free. No se elimina nada.",
                "Para conservar las funciones Pro, elige un plan antes de esa fecha. La prueba no "
                "requiere tarjeta, así que no se te cobrará nada si no haces nada.",
            ),
            button="Ver planes",
            note="Recibes este e-mail solo porque elegiste recibir recordatorios de Portfyl.",
            link="Cancelar la suscripción a estos e-mails",
            footer_reason="lifecycle",
        ),
    },
    footer_reasons={
        "account": "Recibes este e-mail porque trata sobre tu cuenta de Portfyl.",
        "address": "Recibes este e-mail porque alguien ha introducido esta dirección en Portfyl.",
        "lifecycle": "Elegiste recibir consejos y recordatorios de Portfyl (Jakub Zoubek, Brusinková 1983, "
        "252 28 Černošice, República Checa). Puedes detenerlos cuando quieras con el enlace para darte de "
        "baja de arriba.",
    },
    footer_help="¿Necesitas ayuda? support@portfyl.com",
    unknown_device="Dispositivo desconocido",
    unknown_country="Desconocido",
    refund_full_amount="El importe total que pagaste",
    phone_label="tel.",
    decimal_separator=",",
    months=(
        "enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre", "noviembre", "diciembre",
    ),
    date_pattern="{day} de {month} de {year}",
    datetime_pattern="{date}, {time} UTC",
)
