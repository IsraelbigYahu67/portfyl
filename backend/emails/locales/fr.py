"""French e-mail copy (vous, "e-mail" as in the app dictionary)."""

from emails.catalog import EmailContent, EmailKind, EmailSection, Locale

LOCALE = Locale(
    messages={
        EmailKind.VERIFY_EMAIL: EmailContent(
            subject="Confirmez votre e-mail pour Portfyl",
            preheader="Un clic et votre compte est prêt.",
            heading="Confirmez votre e-mail",
            paragraphs=(
                "Bienvenue sur Portfyl ! Confirmez **{email}** "
                "pour terminer la création de votre compte.",
            ),
            button="Confirmer l'e-mail",
            note="Si vous n'avez pas créé de compte Portfyl, "
            "vous pouvez ignorer cet e-mail.",
            footer_reason="address",
        ),
        EmailKind.PASSWORD_RESET: EmailContent(
            subject="Réinitialisez votre mot de passe Portfyl",
            preheader="Choisissez un nouveau mot de passe. Le lien est valable 1 heure.",
            heading="Réinitialiser votre mot de passe",
            paragraphs=(
                "Nous avons reçu une demande de réinitialisation du mot de passe "
                "de **{email}**. Choisissez-en un nouveau avec le bouton ci-dessous. "
                "Le lien est valable 1 heure.",
            ),
            button="Choisissez un nouveau mot de passe",
            note="Si vous n'êtes pas à l'origine de cette demande, vous pouvez "
            "ignorer cet e-mail. Votre mot de passe reste inchangé.",
            footer_reason="address",
        ),
        EmailKind.PASSWORD_CHANGED: EmailContent(
            subject="Votre mot de passe Portfyl a été modifié",
            preheader="Si c'était vous, il n'y a rien d'autre à faire.",
            heading="Votre mot de passe a été modifié",
            paragraphs=(
                "Le mot de passe de **{email}** vient d'être modifié. Si c'était vous, il n'y a rien d'autre à faire.",
            ),
            facts=(("Quand", "{datetime}"),),
            button="Ce n'était pas moi",
            note="Le bouton vous permet de réinitialiser tout de suite le mot de passe. Si cela ne fonctionne pas, écrivez à support@portfyl.com.",
            footer_reason="account",
        ),
        EmailKind.ACCOUNT_DELETION_SCHEDULED: EmailContent(
            subject="Votre compte Portfyl sera supprimé le {date}",
            preheader="Vous pouvez changer d'avis d'ici là.",
            heading="La suppression du compte est programmée",
            paragraphs=(
                "Vous nous avez demandé de supprimer votre compte Portfyl et toutes ses données. Vous pouvez changer d'avis jusqu'à la date ci-dessous.",
            ),
            facts=(("Compte", "{email}"), ("Suppression le", "{date}")),
            button="Conserver mon compte",
            note="Si vous n'êtes pas à l'origine de cette demande, annulez-la avec le bouton et changez votre mot de passe.",
            footer_reason="account",
        ),
        EmailKind.ACCOUNT_DELETED: EmailContent(
            subject="Votre compte Portfyl a été supprimé",
            preheader="Le dernier e-mail concernant ce compte.",
            heading="Votre compte est supprimé",
            paragraphs=(
                "Nous avons supprimé le compte **{email}** et ses données, comme vous l'avez demandé. C'est le dernier e-mail que nous vous envoyons à ce sujet.",
                "Vous pouvez revenir et en créer un nouveau quand vous voulez.",
            ),
            note="Une question ? Écrivez à support@portfyl.com.",
            footer_reason="account",
        ),
        EmailKind.NEW_SIGN_IN: EmailContent(
            subject="Nouvelle connexion à votre compte Portfyl",
            preheader="Si c'était vous, il n'y a rien d'autre à faire.",
            heading="Nouvelle connexion à votre compte",
            paragraphs=("Nous avons remarqué une nouvelle connexion à votre compte Portfyl.",),
            facts=(
                ("Appareil", "{device}"),
                ("Pays", "{country}"),
                ("Quand", "{datetime}"),
            ),
            button="Vérifier vos appareils",
            note="Ce n'était pas vous ? Réinitialisez tout de suite votre mot de passe et déconnectez les autres appareils.",
            link="Réinitialiser mon mot de passe",
            footer_reason="account",
        ),
        EmailKind.WITHDRAWAL_CONFIRMED: EmailContent(
            subject="Nous avons reçu votre rétractation du contrat Portfyl",
            preheader="Votre abonnement est résilié et votre paiement est remboursé.",
            heading="Rétractation confirmée",
            paragraphs=(
                "Nous avons reçu votre rétractation du contrat d'abonnement **{plan}** pour **{email}**. L'abonnement est résilié et nous avons demandé au prestataire de paiement de vous rembourser le montant indiqué ci-dessous, c'est-à-dire l'intégralité de ce que vous avez payé. Nous ne retenons rien.",
                "L'argent revient sur votre moyen de paiement d'origine, en général sous 5 à 10 jours ouvrés. Le prestataire de paiement envoie son propre reçu. Votre espace de travail est conservé dans l'offre Free, sauf si vous l'avez supprimé dans le cadre de la rétractation.",
            ),
            facts=(("Contrat", "Portfyl {plan}"), ("Commandé le", "{order_date}"), ("Rétractation reçue", "{datetime}"), ("Remboursement", "{amount}")),
            note="Des questions ? Écrivez à support@portfyl.com.",
            footer_reason="account",
        ),
        EmailKind.PAYMENT_FAILED: EmailContent(
            subject="Le paiement de votre abonnement Portfyl a échoué",
            preheader="Mettez à jour votre moyen de paiement pour conserver votre offre {plan}.",
            heading="Nous n'avons pas pu débiter votre moyen de paiement",
            paragraphs=(
                "Le dernier paiement de votre offre **{plan}** Portfyl n'a pas abouti. Votre offre reste active jusqu'au **{date}**, le temps que le prestataire de paiement réessaie.",
                "Pour la conserver, mettez à jour votre moyen de paiement d'ici là. Ensuite, l'espace de travail passera à l'offre Free. Rien n'est supprimé.",
            ),
            button="Mettre à jour le moyen de paiement",
            note="C'est déjà réglé ? Vous pouvez alors ignorer cet e-mail.",
            footer_reason="account",
        ),
        EmailKind.SUBSCRIPTION_CONFIRMED: EmailContent(
            subject="Portfyl {plan} : confirmation de votre contrat",
            preheader="Prix, renouvellement, bouton de rétractation et conditions au même endroit.",
            heading="Votre contrat est confirmé",
            paragraphs=(
                "Merci d'avoir souscrit Portfyl **{plan}**. Cet e-mail confirme le contrat "
                "pour **{email}**. Nous l'envoyons avant l'activation de vos fonctionnalités payantes.",
                "Conservez-le : il contient ce que la loi nous impose de confirmer par écrit. Le "
                "vendeur est Jakub Zoubek, Brusinková 1983, 252 28 Černošice, République tchèque "
                "(support@portfyl.com{phone}). Le reçu de paiement vous est envoyé séparément par notre "
                "partenaire de paiement, Link (Stripe), qui encaisse le paiement.",
                "Les conditions d'utilisation dans la version en vigueur lors de votre commande sont jointes à cet e-mail au format PDF, en anglais.",
            ),
            facts=(
                ("Contrat", "Portfyl {plan}"),
                ("Prix par mois, TVA comprise", "{price}"),
                ("Commandé le", "{datetime}"),
                ("Renouvellement", "Chaque mois, jusqu'à votre résiliation"),
                ("Durée minimale", "Aucune"),
                ("Conditions d'utilisation", "Version {terms_version}"),
            ),
            sections=(
                EmailSection(
                    heading="Renouvellement et résiliation",
                    paragraphs=(
                        "L'abonnement est renouvelé automatiquement chaque mois au même prix "
                        "jusqu'à ce que vous le résiliiez. Il n'y a pas de durée minimale. Vous pouvez "
                        "le résilier à tout moment sur la page Formules avec le bouton « Résilier "
                        "l'abonnement » ; la résiliation prend effet à la fin du mois que vous avez "
                        "déjà payé.",
                    ),
                ),
                EmailSection(
                    heading="Votre droit de rétractation",
                    paragraphs=(
                        "En tant que consommateur, vous pouvez vous rétracter de ce contrat dans un "
                        "délai de 14 jours à compter de la commande, sans donner de motif. Le plus "
                        "simple : ouvrez la page Formules et appuyez sur le bouton **« Se rétracter du "
                        "contrat ici »** dans le récapitulatif « Votre abonnement », en haut de la "
                        "page. Il y reste pendant toute la durée du délai de rétractation, même si "
                        "vous résiliez entre-temps l'abonnement. Vous pouvez aussi vous rétracter par "
                        "toute déclaration dénuée d'ambiguïté envoyée à support@portfyl.com, par "
                        "exemple avec le formulaire type ci-dessous.",
                        "Vous avez demandé que l'abonnement commence immédiatement. Si vous vous rétractez dans "
                        "les 14 jours, nous vous remboursons l'intégralité du montant payé, sans rien retenir, "
                        "sur votre moyen de paiement d'origine sans retard excessif, au plus tard dans les 14 "
                        "jours suivant la réception de votre rétractation.",
                        "Vous pouvez également exercer votre droit de rétractation en ligne à l'adresse {withdrawal_url}.",
                    ),
                ),
                EmailSection(
                    heading="Votre demande de commencement immédiat",
                    paragraphs=(
                        "Avant de payer, vous nous avez expressément demandé de commencer l'abonnement "
                        "immédiatement. Si vous vous rétractez dans les 14 jours, nous vous remboursons "
                        "l'intégralité du montant payé. Nous avons enregistré cette demande le "
                        "**{consent_datetime}** (version du texte {consent_version}).",
                    ),
                ),
                EmailSection(
                    heading="Formulaire type de rétractation",
                    paragraphs=(
                        "Veuillez compléter et renvoyer le présent formulaire uniquement si vous "
                        "souhaitez vous rétracter du contrat. Son utilisation n'est pas obligatoire.",
                    ),
                    lines=(
                        "À l'attention de : Jakub Zoubek, Brusinková 1983, 252 28 Černošice, "
                        "République tchèque, e-mail support@portfyl.com",
                        "Je vous notifie par la présente ma rétractation du contrat portant sur la "
                        "prestation du service suivant : abonnement payant au service Portfyl "
                        "(formule : {plan})",
                        "Commandé le : {order_date}",
                        "Nom du consommateur : ……………",
                        "Adresse du consommateur : ……………",
                        "E-mail du compte Portfyl (facultatif) : {email}",
                        "Date : ……………",
                        "Signature du consommateur (uniquement en cas de notification du présent "
                        "formulaire sur papier) : ……………",
                    ),
                    boxed=True,
                ),
            ),
            button="Ouvrir la page Formules",
            note="Les conditions d'utilisation dans la version en vigueur lors de votre commande "
            "(version {terms_version}) s'appliquent à ce contrat. Des questions ? Écrivez à "
            "support@portfyl.com.",
            link="Lire les conditions d'utilisation",
            footer_reason="account",
        ),
        EmailKind.SUBSCRIPTION_DOWNGRADED: EmailContent(
            subject="Votre offre Portfyl est passée à Free",
            preheader="Le paiement a échoué. Vos données sont conservées.",
            heading="Paiement échoué : votre compte est passé à Free",
            paragraphs=(
                "Le paiement de votre offre **{plan}** Portfyl n'a pas abouti, même après les nouvelles tentatives du prestataire de paiement. Le délai de grâce s'est terminé le **{date}** ; l'espace de travail de **{email}** est donc maintenant sur l'offre Free.",
                "Vos données sont conservées : portefeuilles, transactions et imports ne sont pas supprimés. Seules les fonctionnalités de l'offre payante sont désactivées.",
                "Pour retrouver votre offre, choisissez-la de nouveau sur la page Formules et payez avec un moyen de paiement valide.",
            ),
            button="Rétablir mon offre",
            note="Des questions ? Écrivez à support@portfyl.com.",
            footer_reason="account",
        ),
        EmailKind.ACCOUNT_RESTRICTED: EmailContent(
            subject="Votre compte Portfyl a été restreint",
            preheader="Pourquoi nous l'avons fait et comment vous pouvez contester.",
            heading="Votre compte a été restreint",
            paragraphs=(
                "Le **{date}**, nous avons bloqué le compte Portfyl **{email}**. Vous ne pouvez "
                "plus vous y connecter et vos sessions actives ont été fermées. Nous n'avons pas "
                "supprimé vos données pour autant.",
                "**Faits et motifs :** {reason}",
                "**Fondement juridique :** article 15.2 des conditions d'utilisation, "
                "ainsi que l'article 10 lorsque vous avez enfreint les règles d'utilisation, ou "
                "une nécessité de sécurité ou une obligation légale. Cette décision a été prise par "
                "une personne ; elle n'a pas été prise par des moyens automatisés.",
            ),
            bullets=(
                "**Contester la décision :** écrivez à support@portfyl.com et expliquez-nous "
                "pourquoi vous pensez qu'elle est erronée. Nous examinons chaque contestation et "
                "répondons sans retard excessif.",
                "**Autres recours :** vous pouvez aussi saisir un organe de règlement extrajudiciaire "
                "des litiges ou un tribunal. Ces voies vous restent ouvertes, quelle que soit notre "
                "décision.",
                "**Vos données :** vous pouvez nous demander une exportation de vos données "
                "(article 8.6 des conditions).",
            ),
            note="Des questions à ce sujet ? Écrivez à support@portfyl.com.",
            footer_reason="account",
        ),
        EmailKind.WELCOME_TIPS: EmailContent(
            subject="Trois conseils pour bien démarrer avec Portfyl",
            preheader="Import, répartition et dividendes en quelques minutes.",
            heading="Bienvenue sur Portfyl",
            paragraphs=("Merci de votre inscription. Trois petits conseils pour tirer le meilleur de Portfyl :",),
            bullets=(
                "**Importez votre historique.** Sur la page Import, envoyez un export de votre courtier. "
                "Vous voyez un aperçu avant que quoi que ce soit ne soit enregistré.",
                "**Vérifiez votre répartition.** La page Répartition montre comment votre portefeuille est réparti.",
                "**Suivez vos dividendes.** La page Dividendes liste ce que vous avez reçu et ce qui arrive.",
            ),
            button="Ouvrir Portfyl",
            note="Vous recevez cet e-mail uniquement parce que vous avez choisi de recevoir des conseils de Portfyl.",
            link="Se désabonner de ces e-mails",
            footer_reason="lifecycle",
        ),
        EmailKind.IMPORT_NUDGE: EmailContent(
            subject="Votre portefeuille Portfyl est toujours vide",
            preheader="L'import prend environ une minute.",
            heading="Prêt à voir votre portefeuille ?",
            paragraphs=(
                "Vous vous êtes inscrit il y a quelques jours, mais votre espace de travail ne contient "
                "encore aucune transaction. L'import prend environ une minute : téléchargez votre "
                "historique auprès de votre courtier et envoyez-le sur la page Import. Vous voyez un "
                "aperçu avant que quoi que ce soit ne soit enregistré.",
                "Pas de fichier sous la main ? Vous pouvez d'abord explorer avec des données de démonstration.",
            ),
            button="Importer mes transactions",
            note="Vous recevez cet e-mail uniquement parce que vous avez choisi de recevoir des conseils de Portfyl.",
            link="Se désabonner de ces e-mails",
            footer_reason="lifecycle",
        ),
        EmailKind.TRIAL_ENDING: EmailContent(
            subject="Votre période d'essai Portfyl Pro se termine le {date}",
            preheader="Choisissez une offre pour conserver les fonctionnalités Pro.",
            heading="Votre période d'essai Pro touche à sa fin",
            paragraphs=(
                "Votre période d'essai gratuite de Pro se termine le **{date}**. Ensuite, votre espace "
                "de travail passera à l'offre Free. Rien n'est supprimé.",
                "Pour conserver les fonctionnalités Pro, choisissez une offre d'ici là. La période "
                "d'essai ne demande aucune carte : vous ne serez donc pas débité si vous ne faites rien.",
            ),
            button="Voir les offres",
            note="Vous recevez cet e-mail uniquement parce que vous avez choisi de recevoir des rappels de Portfyl.",
            link="Se désabonner de ces e-mails",
            footer_reason="lifecycle",
        ),
    },
    footer_reasons={
        "account": "Vous recevez cet e-mail parce qu'il concerne votre compte Portfyl.",
        "address": "Vous recevez cet e-mail parce que quelqu'un a saisi cette adresse sur Portfyl.",
        "lifecycle": "Vous avez choisi de recevoir des conseils et des rappels de Portfyl (Jakub Zoubek, "
        "Brusinková 1983, 252 28 Černošice, République tchèque). Vous pouvez les arrêter à tout moment "
        "avec le lien de désabonnement ci-dessus.",
    },
    footer_help="Besoin d'aide ? support@portfyl.com",
    unknown_device="Appareil inconnu",
    unknown_country="Inconnu",
    refund_full_amount="La totalité du montant payé",
    phone_label="tél.",
    decimal_separator=",",
    months=(
        "janvier", "février", "mars", "avril", "mai", "juin", "juillet", "août", "septembre", "octobre", "novembre", "décembre",
    ),
    date_pattern="{day} {month} {year}",
    datetime_pattern="{date}, {time} UTC",
)
