#include <QApplication>
#include <QFrame>
#include <QHBoxLayout>
#include <QLabel>
#include <QLineEdit>
#include <QListWidget>
#include <QMainWindow>
#include <QPushButton>
#include <QTextEdit>
#include <QVBoxLayout>

static QLabel *label(const QString &text, int size, const QString &color = "#e9edf5") {
    auto *l = new QLabel(text);
    l->setStyleSheet(QString("color:%1;font-size:%2px;").arg(color).arg(size));
    return l;
}

int main(int argc, char *argv[]) {
    QApplication app(argc, argv);
    app.setApplicationName("XCoder");
    app.setStyleSheet("QWidget{background:#10131b;color:#e9edf5;font-family:'Segoe UI';} QLineEdit,QTextEdit{background:#1b202b;border:1px solid #2a3140;border-radius:10px;padding:10px;color:#e9edf5;} QPushButton{background:#6c5ce7;border:0;border-radius:10px;padding:10px 16px;color:white;font-weight:600;} QListWidget{background:transparent;border:0;} QListWidget::item{padding:14px;border-radius:10px;} QListWidget::item:selected{background:#242a38;} QFrame#panel{background:#171b25;border:1px solid #242a36;border-radius:14px;}");
    QMainWindow window;
    window.setWindowTitle("XCoder — общайся и делись идеями");
    window.resize(1180, 760);
    auto *root = new QWidget;
    auto *layout = new QHBoxLayout(root);
    layout->setContentsMargins(18,18,18,18); layout->setSpacing(16);

    auto *nav = new QFrame; nav->setObjectName("panel"); nav->setFixedWidth(210);
    auto *nl = new QVBoxLayout(nav); nl->setContentsMargins(16,18,16,16);
    nl->addWidget(label("✳ XCoder", 25, "#a99cff")); nl->addSpacing(20);
    for (const auto &item : {"◉   Сообщения", "⌂   Лента", "◌   Серверы", "☆   Сохранённое"}) {
        auto *b = new QPushButton(item); b->setStyleSheet("text-align:left;background:transparent;padding:12px;color:#c8ceda;"); nl->addWidget(b);
    }
    nl->addStretch(); nl->addWidget(label("ТВОЙ ПРОФИЛЬ", 11, "#858da0")); nl->addWidget(label("●  Alex · на связи", 14));

    auto *chats = new QFrame; chats->setObjectName("panel"); chats->setFixedWidth(270);
    auto *cl = new QVBoxLayout(chats); cl->setContentsMargins(14,16,14,14);
    cl->addWidget(label("Сообщения",22)); auto *search = new QLineEdit; search->setPlaceholderText("Найти чат..."); cl->addWidget(search);
    auto *list = new QListWidget;
    for (const auto &s : {"🟣  Команда XCoder\n     Новая сборка готова!", "🟢  Мира\n     Скинула макет 👀", "🟠  Dev сервер\n     Sam: кто на созвоне?", "🔵  Никита\n     Спасибо за помощь"}) list->addItem(s);
    list->setCurrentRow(0); cl->addWidget(list);

    auto *main = new QWidget; auto *ml = new QVBoxLayout(main); ml->setContentsMargins(0,0,0,0); ml->setSpacing(14);
    auto *feed = new QFrame; feed->setObjectName("panel"); auto *fl = new QVBoxLayout(feed); fl->setContentsMargins(22,18,22,18);
    auto *top = new QHBoxLayout; top->addWidget(label("Лента сообщества",22)); top->addStretch(); top->addWidget(label("⌕   Поиск",14,"#aeb5c4")); fl->addLayout(top);
    auto *post = new QFrame; post->setObjectName("panel"); auto *pl = new QVBoxLayout(post); pl->setContentsMargins(18,16,18,16);
    pl->addWidget(label("✦  Сегодня в XCoder",13,"#a99cff")); pl->addWidget(label("Создаём крутые вещи вместе",20)); pl->addWidget(label("Покажи, над чем работаешь, найди команду или просто загляни в обсуждения. Здесь идеи встречаются с людьми.",14,"#aeb5c4"));
    auto *actions = new QHBoxLayout; actions->addWidget(label("♡  24     ◯  8 ответов",13,"#aeb5c4")); actions->addStretch(); actions->addWidget(label("# знакомства   # разработка",12,"#a99cff")); pl->addLayout(actions); fl->addWidget(post); ml->addWidget(feed,1);
    auto *chat = new QFrame; chat->setObjectName("panel"); auto *hl = new QVBoxLayout(chat); hl->setContentsMargins(20,16,20,16);
    auto *head = new QHBoxLayout; head->addWidget(label("Команда XCoder",19)); head->addStretch(); head->addWidget(label("●  8 участников",12,"#73d8a0")); hl->addLayout(head);
    auto *messages = new QTextEdit; messages->setReadOnly(true); messages->setText("Mira   14:32\nМакет обновила — посмотрите в ленте!\n\nSam   14:35\nКласс, особенно нравится новая палитра ✨\n\nYou   14:38\nСобрал первый экран XCoder. Что думаете?\n\nMira   14:40\nВыглядит отлично! 🚀"); hl->addWidget(messages,1);
    auto *send = new QHBoxLayout; auto *input = new QLineEdit; input->setPlaceholderText("Написать сообщение…"); auto *button = new QPushButton("Отправить"); send->addWidget(input,1); send->addWidget(button); hl->addLayout(send); ml->addWidget(chat,1);
    QObject::connect(button,&QPushButton::clicked,[input,messages]{ if (!input->text().trimmed().isEmpty()) { messages->append("\nYou   сейчас\n"+input->text().toHtmlEscaped()); input->clear(); } });
    layout->addWidget(nav); layout->addWidget(chats); layout->addWidget(main,1); window.setCentralWidget(root); window.show(); return app.exec();
}

