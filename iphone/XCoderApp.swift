import SwiftUI

private let ink = Color(red: 0.06, green: 0.07, blue: 0.10)
private let panel = Color(red: 0.10, green: 0.12, blue: 0.16)
private let violet = Color(red: 0.66, green: 0.59, blue: 1.0)

struct Chat: Identifiable { let id = UUID(); let name: String; let icon: String; let preview: String; let tint: Color }

@main
struct XCoderApp: App {
    var body: some Scene { WindowGroup { HomeView().preferredColorScheme(.dark) } }
}

struct HomeView: View {
    @State private var selected = "Команда XCoder"
    @State private var draft = ""
    @State private var sent: [String] = []
    private let chats = [
        Chat(name: "Команда XCoder", icon: "🟣", preview: "Новая сборка готова!", tint: .purple),
        Chat(name: "Мира", icon: "🟢", preview: "Скинула макет 👀", tint: .green),
        Chat(name: "Dev сервер", icon: "🟠", preview: "кто на созвоне?", tint: .orange),
        Chat(name: "Никита", icon: "🔵", preview: "Спасибо за помощь", tint: .blue)
    ]
    var body: some View {
        TabView {
            NavigationStack { messagesScreen }.tabItem { Label("Чаты", systemImage: "bubble.left.and.bubble.right.fill") }
            NavigationStack { feedScreen }.tabItem { Label("Лента", systemImage: "sparkles") }
            NavigationStack { serversScreen }.tabItem { Label("Серверы", systemImage: "person.3.fill") }
            NavigationStack { profileScreen }.tabItem { Label("Профиль", systemImage: "person.crop.circle") }
        }.tint(violet).background(ink)
    }
    private var messagesScreen: some View {
        VStack(spacing: 0) {
            ScrollView(.horizontal, showsIndicators: false) { HStack(spacing: 12) { ForEach(chats) { chat in Button { selected = chat.name } label: { VStack(alignment: .leading, spacing: 8) { Text("\(chat.icon)  \(chat.name)").font(.subheadline.bold()).foregroundStyle(.white).lineLimit(1); Text(chat.preview).font(.caption).foregroundStyle(.white.opacity(0.55)).lineLimit(1) }.padding(14).frame(width: 205, alignment: .leading).background(panel, in: RoundedRectangle(cornerRadius: 16)).overlay(RoundedRectangle(cornerRadius: 16).stroke(selected == chat.name ? violet : .clear, lineWidth: 1.5)) } } }.padding(.horizontal).padding(.vertical, 12) }
            ScrollView { VStack(alignment: .leading, spacing: 18) { HStack { Text(selected).font(.title3.bold()); Spacer(); Label("8 онлайн", systemImage: "circle.fill").font(.caption).foregroundStyle(.green) }.padding(.top, 12)
                message("Mira", "Макет обновила — посмотрите в ленте!", "14:32", incoming: true)
                message("Sam", "Класс, особенно нравится новая палитра ✨", "14:35", incoming: true)
                message("Ты", "Собрал первый экран XCoder. Что думаете?", "14:38", incoming: false)
                message("Mira", "Выглядит отлично! 🚀", "14:40", incoming: true)
                ForEach(Array(sent.enumerated()), id: \.offset) { _, text in message("Ты", text, "сейчас", incoming: false) }
            }.padding(.horizontal, 16) }.frame(maxWidth: .infinity, maxHeight: .infinity).background(ink)
            HStack(spacing: 10) { TextField("Написать сообщение…", text: $draft).padding(13).background(panel, in: RoundedRectangle(cornerRadius: 14)); Button { let value = draft.trimmingCharacters(in: .whitespacesAndNewlines); if !value.isEmpty { sent.append(value); draft = "" } } label: { Image(systemName: "arrow.up").font(.headline).foregroundStyle(.white).frame(width: 46, height: 46).background(violet, in: RoundedRectangle(cornerRadius: 14)) } }.padding()
        }.background(ink).navigationTitle("✳ XCoder").toolbarBackground(ink, for: .navigationBar)
    }
    private func message(_ author: String, _ text: String, _ time: String, incoming: Bool) -> some View {
        VStack(alignment: incoming ? .leading : .trailing, spacing: 5) { HStack { Text(author).font(.caption.bold()).foregroundStyle(incoming ? violet : Color.green); Text(time).font(.caption2).foregroundStyle(.white.opacity(0.4)) }; Text(text).font(.body).foregroundStyle(.white).padding(12).background(incoming ? panel : Color(red: 0.30, green: 0.25, blue: 0.56), in: RoundedRectangle(cornerRadius: 15)) }.frame(maxWidth: .infinity, alignment: incoming ? .leading : .trailing)
    }
    private var feedScreen: some View {
        ScrollView { VStack(alignment: .leading, spacing: 16) { HStack { Text("Лента сообщества").font(.largeTitle.bold()); Spacer(); Image(systemName: "magnifyingglass").foregroundStyle(violet) }
            HStack { Image(systemName: "person.crop.circle.fill").font(.title2).foregroundStyle(violet); TextField("Чем хочешь поделиться?", text: $draft); Button { if !draft.isEmpty { sent.append(draft); draft = "" } } label: { Image(systemName: "plus.circle.fill").font(.title2).foregroundStyle(violet) } }.padding(14).background(panel, in: RoundedRectangle(cornerRadius: 16))
            post(author: "Команда XCoder", tag: "# знакомства", text: "Создаём крутые вещи вместе ✨\nПокажи, над чем работаешь, найди команду или загляни в обсуждения. Здесь идеи встречаются с людьми.", likes: 24)
            post(author: "Mira", tag: "# дизайн", text: "Новая палитра для нашего проекта. Как вам сочетание фиолетового и графитового? 🎨", likes: 18)
        }.padding(16) }.background(ink).navigationTitle("✳ XCoder").toolbarBackground(ink, for: .navigationBar)
    }
    private func post(author: String, tag: String, text: String, likes: Int) -> some View { VStack(alignment: .leading, spacing: 12) { HStack { Image(systemName: "person.crop.circle.fill").font(.title2).foregroundStyle(violet); VStack(alignment: .leading) { Text(author).font(.subheadline.bold()); Text("сегодня · \(tag)").font(.caption).foregroundStyle(violet) }; Spacer(); Image(systemName: "ellipsis").foregroundStyle(.white.opacity(0.55)) }; Text(text).font(.body).lineSpacing(4); Divider().overlay(.white.opacity(0.1)); HStack(spacing: 24) { Label("\(likes)", systemImage: "heart"); Label("8", systemImage: "bubble.right"); Image(systemName: "square.and.arrow.up"); Spacer(); Image(systemName: "bookmark") }.font(.subheadline).foregroundStyle(.white.opacity(0.65)) }.padding(16).background(panel, in: RoundedRectangle(cornerRadius: 18)) }
    private var serversScreen: some View { List { Section("Твои серверы") { Label("XCoder Community", systemImage: "number.circle.fill").tint(violet); Label("Дизайн-мастерская", systemImage: "paintpalette.fill").tint(.pink); Label("Swift & C++", systemImage: "chevron.left.forwardslash.chevron.right").tint(.cyan) }; Section { Text("Серверы объединяют тематические каналы, чаты и голосовые комнаты.").foregroundStyle(.secondary) } }.scrollContentBackground(.hidden).background(ink).navigationTitle("Серверы") }
    private var profileScreen: some View { VStack(spacing: 16) { Image(systemName: "person.crop.circle.fill").font(.system(size: 82)).foregroundStyle(violet); Text("Alex").font(.title.bold()); Label("На связи", systemImage: "circle.fill").font(.caption).foregroundStyle(.green); Text("Разработчик · делаю XCoder").foregroundStyle(.white.opacity(0.6)); HStack { stat("12", "постов"); stat("48", "друзей"); stat("3", "сервера") }.padding(.top, 12); Spacer() }.padding(.top, 36).frame(maxWidth: .infinity).background(ink).navigationTitle("Профиль") }
    private func stat(_ value: String, _ title: String) -> some View { VStack { Text(value).font(.title2.bold()).foregroundStyle(violet); Text(title).font(.caption).foregroundStyle(.secondary) }.frame(maxWidth: .infinity).padding(14).background(panel, in: RoundedRectangle(cornerRadius: 14)) }
}

