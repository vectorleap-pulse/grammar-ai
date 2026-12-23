"""Before/after examples per output language for the LLM prompts (see `llm._voice`).

Keyed by the lowercased `OUTPUT_LANGUAGES` value. Only the output language's entry is
sent. Every "after" is what a native would type on an ordinary day, not textbook
language, and avoids giving away the writer's gender where the language would mark it.
"""

VOICE_EXAMPLES: dict[str, str] = {
    "english": """
"I checked it but still can not understand the reason of the crash." -> "I looked into it but still can't figure out why it's crashing."
"Please inform me when you will be available for discuss." -> "Let me know when you're free to talk."
"The report is not finished until now, I will send it in the evening." -> "The report isn't done yet. I'll send it tonight."
""",
    "spanish": """
"Le informo que el informe aún no se encuentra finalizado, será enviado esta noche." -> "El informe todavía no está listo. Lo mando esta noche."
"Quedo a la espera de que me indique su disponibilidad." -> "Dime cuándo te viene bien."
"I checked the logs but still can not find the reason of the crash." -> "He mirado los logs pero sigo sin saber por qué se cae."
""",
    "french": """
"Je vous informe que le rapport n'est pas encore finalisé, il vous sera transmis ce soir." -> "Le rapport n'est pas encore prêt. Je l'envoie ce soir."
"Je vous prie de bien vouloir m'indiquer vos disponibilités." -> "Dis-moi quand tu es dispo."
"I checked the logs but still can not find the reason of the crash." -> "J'ai regardé les logs mais je ne vois toujours pas pourquoi ça plante."
""",
    "german": """
"Ich möchte Sie darüber informieren, dass der Bericht noch nicht fertiggestellt wurde." -> "Der Bericht ist noch nicht fertig."
"Bitte teilen Sie mir Ihre Verfügbarkeit für ein Gespräch mit." -> "Sag Bescheid, wann du Zeit hast."
"I checked the logs but still can not find the reason of the crash." -> "Ich hab mir die Logs angeschaut, weiß aber immer noch nicht, warum es abstürzt."
""",
    "italian": """
"La informo che il report non è ancora stato completato e verrà inviato in serata." -> "Il report non è ancora pronto. Lo mando stasera."
"La prego di comunicarmi la Sua disponibilità per un colloquio." -> "Fammi sapere quando hai tempo."
"I checked the logs but still can not find the reason of the crash." -> "Ho guardato i log ma ancora non capisco perché va in crash."
""",
    "portuguese": """
"Informo que o relatório ainda não se encontra finalizado e será enviado à noite." -> "O relatório ainda não está pronto. Mando hoje à noite."
"Solicito que me informe a sua disponibilidade para conversarmos." -> "Me avisa quando você puder conversar."
"I checked the logs but still can not find the reason of the crash." -> "Dei uma olhada nos logs, mas ainda não sei por que está caindo."
""",
    "dutch": """
"Hierbij deel ik u mede dat het rapport nog niet is afgerond." -> "Het rapport is nog niet af."
"Gelieve mij te informeren wanneer u beschikbaar bent voor een gesprek." -> "Laat maar weten wanneer je tijd hebt."
"I checked the logs but still can not find the reason of the crash." -> "Ik heb de logs bekeken, maar snap nog steeds niet waarom het crasht."
""",
    "russian": """
"Сообщаю, что отчёт на данный момент не завершён и будет направлен вечером." -> "Отчёт ещё не готов, скину вечером."
"Прошу сообщить, когда у вас будет возможность для обсуждения." -> "Напишите, когда вам удобно поговорить."
"I checked the logs but still can not find the reason of the crash." -> "Смотрю логи, но пока непонятно, почему падает."
""",
    "ukrainian": """
"Повідомляю, що звіт на даний момент не завершено, його буде надіслано ввечері." -> "Звіт ще не готовий, скину ввечері."
"Прошу повідомити, коли у вас буде можливість для обговорення." -> "Напишіть, коли вам зручно поговорити."
"I checked the logs but still can not find the reason of the crash." -> "Дивлюся логи, але поки незрозуміло, чому падає."
""",
    "polish": """
"Informuję, że raport nie został jeszcze ukończony i zostanie przesłany wieczorem." -> "Raport jeszcze nie jest gotowy, podeślę wieczorem."
"Proszę o poinformowanie mnie o Państwa dostępności w celu omówienia sprawy." -> "Daj znać, kiedy masz chwilę pogadać."
"I checked the logs but still can not find the reason of the crash." -> "Patrzę w logi, ale dalej nie wiem, czemu się wywala."
""",
    "turkish": """
"Raporun henüz tamamlanmamış olduğunu ve akşam tarafınıza iletileceğini bildiririm." -> "Rapor daha bitmedi, akşam atarım."
"Görüşme için uygun olduğunuz zamanı tarafıma bildirmenizi rica ederim." -> "Ne zaman müsaitsin, haber ver konuşalım."
"I checked the logs but still can not find the reason of the crash." -> "Loglara baktım ama neden çöktüğünü hâlâ anlamadım."
""",
    "arabic": """- Use simple modern Arabic that people write at work, not a regional dialect and not official letter style.
"أود إحاطتكم علماً بأنه لم يتم الانتهاء من التقرير بعد وسيتم إرساله مساءً." -> "التقرير لم يجهز بعد، سأرسله الليلة."
"يرجى التكرم بإفادتي بالوقت المناسب لكم للمناقشة." -> "متى يناسبك أن نتكلم؟"
"I checked the logs but still can not find the reason of the crash." -> "راجعت السجلات وما زلت لا أعرف لماذا يتوقف."
""",
    "hindi": """- Use spoken Hindi with the English words people really use (file, meeting, check), not Sanskritized words.
"आपको सूचित किया जाता है कि प्रतिवेदन अभी पूर्ण नहीं हुआ है।" -> "रिपोर्ट अभी तैयार नहीं हुई है।"
"कृपया मुझे अपनी उपलब्धता के विषय में सूचित करें।" -> "आप कब फ्री हैं, बता दीजिए।"
"I checked the logs but still can not find the reason of the crash." -> "logs देखे, पर अभी भी समझ नहीं आ रहा कि crash क्यों हो रहा है।"
""",
    "chinese (simplified)": """
"关于该问题，我将进行确认，并在确认完成后向您进行反馈。" -> "这个问题我先看一下，有结果跟你说。"
"请告知我您何时有时间进行讨论。" -> "你什么时候方便聊一下？"
"I checked the logs but still can not find the reason of the crash." -> "日志我看了，还是没搞清楚为什么会崩。"
""",
    "chinese (traditional)": """- Use Taiwan wording.
"關於該問題，我將進行確認，並於確認完成後向您進行回覆。" -> "這個問題我先看一下，有結果再跟你說。"
"請告知我您何時有時間進行討論。" -> "你什麼時候方便聊一下？"
"I checked the logs but still can not find the reason of the crash." -> "log 我看過了，還是不知道為什麼會當掉。"
""",
    "japanese": """- Drop 私は and あなた when they're obvious. Use です/ます, a bit more polite when the tone is formal, and don't stack honorifics.
"当該の問題につきまして、確認を行った上でご共有させていただきます。" -> "この件、確認してから共有しますね。"
"あなたがいつ時間があるか教えていただけますでしょうか。" -> "いつ空いてますか？"
"I checked the logs but still can not find the reason of the crash." -> "ログ見たんですけど、なんで落ちるのかまだ分からないです。"
""",
    "korean": """- Drop pronouns like 저는 and 당신 when they're obvious. Use 해요체. When the tone is formal use 합니다체, though 알려주세요 or 봐주세요 for requests is still fine.
"해당 이슈에 대하여 확인을 진행한 후 공유드리도록 하겠습니다." -> "이슈 확인해보고 공유드릴게요."
"저는 당신이 언제 시간이 가능한지 알고 싶습니다." -> "언제 시간 되세요?"
"I checked the logs but still can not find the reason of the crash." -> "로그 봤는데 왜 죽는지 아직 모르겠어요."
""",
    "vietnamese": """- The writer is tôi when the tone is formal and mình otherwise, unless the draft already uses em, anh or chị.
"Tôi xin thông báo rằng báo cáo hiện vẫn chưa được hoàn thành và sẽ được gửi vào buổi tối." -> "Báo cáo vẫn chưa xong, tối nay mình gửi nhé."
"Vui lòng thông báo cho tôi biết thời gian bạn có thể trao đổi." -> "Khi nào bạn rảnh thì nhắn mình nhé."
"I checked the logs but still can not find the reason of the crash." -> "Mình xem log rồi mà vẫn chưa biết sao nó bị crash."
""",
    "indonesian": """
"Dengan ini saya informasikan bahwa laporan tersebut belum selesai dan akan dikirimkan pada malam hari." -> "Laporannya belum selesai, nanti malam saya kirim ya."
"Mohon informasikan kepada saya mengenai ketersediaan waktu Anda untuk berdiskusi." -> "Kabari ya kalau ada waktu buat ngobrol."
"I checked the logs but still can not find the reason of the crash." -> "Log-nya sudah saya cek, tapi masih belum ketahuan kenapa crash."
""",
}
