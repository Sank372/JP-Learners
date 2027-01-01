"""Short meanings for everyday words, written for learners.

JMdict gives every sense a word has, and the first one is often not the one a learner meets: "to ferry
across" for 渡す, "flesh" for 肉. These come first instead, and the dictionary's own follow in the card.
Entries are separated by |. A word with / and a reading is meant only when it is read that way.
"""


def _table(text: str) -> dict[str, str]:
    found = {}
    for item in text.replace("\n", "|").split("|"):
        if item.strip():
            forms, meaning = item.split(" = ")
            found.update(dict.fromkeys(forms.split(), meaning.strip()))
    return found


MEANINGS = _table("""
ある 有る 在る = there is; to have | いる 居る = to be (people, animals) | 来る くる = to come | 行く いく = to go | する = to do | やる = to do; to give (casual)
なる = to become | できる 出来る = to be able to; to be done | あげる = to give | くれる = to give (to me) | もらう 貰う = to receive; to get
くださる 下さる = to give (to me, respectful) | いただく 頂く = to receive; to eat (humble) | いらっしゃる = to be, come or go (respectful)
おっしゃる 仰る = to say (respectful) | なさる = to do (respectful) | いたす 致す = to do (humble) | まいる 参る = to go; to come (humble)
召し上がる めしあがる = to eat; to drink (respectful) | 申し上げる = to say (humble) | 申す もうす = to say; to be called (humble) | 伺う うかがう = to visit; to ask (humble)
ござる = to be; to have (polite) | かける 掛ける = to hang; to put on | かかる 掛かる = to take (time, money) | つける = to attach; to turn on | 付ける = to attach; to put on
点ける = to turn on | つく 付く = to stick; to be attached | 着く = to arrive | 差す さす = to shine; to put up | 指す = to point at | 刺す = to stab | 引く ひく = to pull
弾く/ひく = to play (piano, guitar) | 弾ける/ひける = to be able to play (piano, guitar) | 書ける = to be able to write | 聞ける = to be able to hear or ask | 言える = to be able to say | 使える = to be usable; can use | 弾く/はじく = to flick; to repel | 取る とる = to take; to get | 立てる = to stand up; to set up | 出る = to go out; to leave | 出す = to take out; to hand in
浴びる あびる = to bathe in; to take (a shower) | 締める = to fasten; to tie | 下げる = to lower | 泊まる 泊る = to stay (overnight) | 見える = to be visible; to look like
見る みる = to see; to watch | 聞く きく = to hear; to ask | 聴く = to listen to | 聞こえる = to be heard | 知る = to know; to find out | 分かる わかる = to understand; to know
迎える = to welcome; to go to meet | 戻る もどる = to go back; to return | 焼く = to grill; to burn | 焼ける = to be grilled; to burn | 寄る = to stop by; to come near
沸く = to boil | 渡す = to hand over; to give | 渡る = to cross | 休む = to rest; to take a day off | 違う ちがう = to be different; to be wrong | 太る = to gain weight
痩せる やせる = to lose weight | 吸う = to breathe in; to smoke | 習う = to learn (from someone) | 通う = to go regularly; to commute | 直る = to be fixed | 鳴く = to make a sound (animals)
合う = to fit; to match | 付き合う つきあう = to go out with | 頑張る がんばる = to do one’s best | 切れる = to run out; to break | 入る/はいる = to enter; to go in | はいる = to enter; to go in
受ける = to receive; to take (an exam) | 持つ もつ = to hold; to have | 空く/すく = to become less crowded | 空く/あく = to become free, vacant | 開く/あく = to open
開く/ひらく = to open; to hold (an event) | 止める/とめる = to stop; to park | 止める/やめる やめる = to stop; to quit | 辞める = to quit (a job) | 止む = to stop (rain, wind)
困る = to be in trouble | 遅れる = to be late | 慣れる なれる = to get used to | 怒る = to get angry; to scold | 喜ぶ = to be glad | 悩む = to worry; to struggle with | 迷う = to get lost; to be unsure
断る = to refuse; to turn down | 覚える = to memorize; to remember | 曲がる = to turn; to bend | 過ごす = to spend (time) | 過ぎる = to pass; to go past | 起こす = to wake (someone); to cause
起こる = to happen | 降りる = to get off; to go down | 降る ふる = to fall (rain, snow) | 足りる = to be enough | 込む 混む = to be crowded | 訪れる = to visit | 冷える = to get cold
着替える = to change clothes | 片付ける かたづける = to tidy up | 干す = to hang out to dry | 揚げる = to deep-fry | 落ちる = to fall | 助かる = to be a help; to be saved | 助ける = to help; to rescue
倒れる = to fall over; to collapse | 済む = to be finished | 過ごせる = to be able to spend (time) | 生きる = to live | 暮らす = to live | 住む = to live (in a place) | 勤める = to work for
働く = to work | 送る = to send; to see off | 知らせる = to let know; to inform | 届く = to arrive; to reach | 届ける = to deliver | 増える = to increase | 減る = to decrease | 続く = to continue
選ぶ = to choose | 変わる = to change | 変える = to change (something) | 決まる = to be decided | 決める = to decide | 続ける = to continue (something) | 始まる = to begin
始める = to begin (something) | 終わる = to end; to finish | 閉まる = to close | 止まる とまる = to stop | 壊れる = to break; to be broken | 壊す = to break (something) | 落とす = to drop; to lose
なくす 無くす = to lose | なくなる 無くなる = to run out; to disappear | 亡くなる = to pass away | 見つかる = to be found | 見つける = to find | 間違える = to make a mistake; to mix up
呼ぶ = to call; to invite | 誘う = to invite | 頼む = to ask (a favor); to order | 褒める ほめる = to praise | 叱る = to scold | 振る ふる = to wave; to turn down (a lover) | 触る = to touch
かぶる 被る/かぶる = to put on (a hat) | 脱ぐ = to take off (clothes) | 履く はく = to put on (shoes, trousers) | 着る = to put on; to wear | 似合う = to suit; to look good on | 似る = to look like
乗る = to get on; to ride | 押す = to push; to press | 抜く = to pull out; to overtake | 詰まる = to be blocked; to be packed | 溜まる たまる = to pile up; to collect | 数える = to count
目が覚める = to wake up | 気になる = to be curious or worried about | 気に入る = to like | 気がつく 気が付く 気づく 気付く = to notice | 気をつける 気を付ける = to be careful | お世話になる = to be looked after by
役に立つ = to be useful | 間に合う = to be in time | 迷子になる = to get lost | お風呂に入る = to take a bath | 腹が立つ = to get angry

いい 良い よい = good; OK | ない 無い = there is no; to not have | 多い = many; a lot | 少ない = few; little | すごい 凄い = amazing; terrible | うまい = good at; delicious | 上手い = good at; skilled
美味い 旨い = delicious | 美味しい おいしい = delicious | まずい 不味い = bad-tasting; not good | ひどい 酷い = terrible; awful | おかしい = strange; funny | 可笑しい = funny; strange
かっこいい 格好いい カッコいい カッコイイ = cool; good-looking | 恥ずかしい はずかしい = embarrassing; shy | 懐かしい なつかしい = nostalgic; dear | 細かい = fine; detailed | 狭い = narrow; small (space)
暑い = hot (weather) | 熱い = hot (to the touch) | 寒い = cold (weather) | 冷たい = cold (to the touch) | 濃い = strong; thick | 薄い = thin; weak, pale | 偉い えらい = great; admirable
激しい = intense; violent | 詳しい = detailed; knowing a lot | 眠い 眠たい = sleepy | 欲しい ほしい = wanted; to want | 辛い/からい = spicy; hot | 辛い/つらい つらい = tough; painful | 重い = heavy; serious
軽い = light (weight) | 遅い = slow; late | 速い = fast | 早い = early; quick | 高い = high; expensive | 低い = low; short | 危ない = dangerous | つまらない 詰まらない つまんない = boring
くだらない 下らない = silly; worthless | うるさい = noisy; annoying | だるい = tired; no energy | きつい = tight; tough | 緩い ゆるい = loose | 汚い = dirty | 可愛い かわいい = cute
怖い こわい = scary; afraid | 悔しい くやしい = frustrating; annoyed (at losing) | 寂しい さびしい 淋しい = lonely | 若い = young | 硬い 固い 堅い = hard; stiff | 太い = thick; fat | 細い = thin; narrow | 仕方ない しかたない 仕方がない しかたがない しょうがない しようがない = it can’t be helped
もったいない 勿体ない = wasteful; too good | 気持ちいい = pleasant; feels good | 頭がいい = smart

大変 = hard, tough; very | 大丈夫 = all right; OK | 丈夫 = sturdy; healthy | 上手 = good at; skilled | 下手 = bad at; unskilled | 苦手 = bad at; not fond of | 得意 = good at; one’s strong point
元気 = well; energetic | 賑やか にぎやか = lively; bustling | 無理 = impossible; too much | 無駄 = useless; a waste | 残念 = too bad; disappointing | 適当 = suitable; random | 自由 = free; freedom
安全 = safe; safety | 危険 = dangerous; danger | 失礼 = rude; impolite | 暇 ひま = free time; not busy | 楽 = easy; comfortable | 嫌 いや イヤ = unpleasant; no | 嫌い きらい キライ = disliked; to dislike
好き すき スキ = liked; to like | 大好き = loved; to love | 色々 いろいろ = various; all sorts | 盛ん = popular; thriving | 別 = different; separate | 平気 = fine; not bothered | 不便 = inconvenient
便利 = convenient; handy | 綺麗 きれい キレイ = beautiful; clean | 真面目 まじめ = serious; hard-working | 勝手 = selfish; one’s own way | 不安 = uneasy; anxious | 邪魔 じゃま = in the way; a nuisance
面倒 = a hassle; troublesome | 面倒くさい めんどくさい = a hassle; too much trouble | 大事 = important; precious | 大切 = important; precious | 本当 ほんとう ホント ほんと = true; real | 普通 = normal; usual
健康 = healthy; health | 幸せ しあわせ = happy; happiness | 可能 = possible | 不思議 = strange; mysterious | 可哀想 かわいそう 可哀相 = poor thing; pitiful | 必要 = necessary; needed | 静か = quiet

決して = never (with “not”) | 必ず かならず = without fail; always | よく 良く = often; well | もう = already; (not) anymore | まだ = still; (not) yet | また = again; also | ずっと = the whole time; by far
だいたい 大体 = roughly; mostly | すごく = very; really | 全く まったく = completely; (not) at all | ほとんど = almost; mostly | やはり やっぱり やっぱ = as expected; after all | 結構 けっこう = quite; fine as it is
いよいよ = at last; more and more | 一応 = just in case; more or less | とりあえず = for now; first of all | 今度 = next time; this time | 今回 = this time | さっき 先ほど 先程 = a little while ago | しばらく = for a while
せっかく = after all the trouble; specially | わざわざ = going to the trouble of | つい = without meaning to | しっかり = firmly; properly | ちゃんと = properly | まあ = well; I guess | まさか = surely not; no way
なぜ 何故 なんで 何で = why | どうも = thanks; somehow | 急に = suddenly | 別に = (not) particularly | 多分 たぶん = probably | きっと = surely | 是非 ぜひ = by all means | あまり あんまり = (not) very; (not) much
なるべく = as much as possible | もっと = more | 少し すこし = a little | ちょっと = a little | たくさん 沢山 = a lot; many | いつも = always | すぐ すぐに 直ぐ = right away; soon | 先に = first; ahead
なかなか = quite; (not) easily | どんどん = more and more; quickly | つまり = in other words | しかも = what’s more | ただ = only; but | はっきり = clearly | ゆっくり = slowly; without hurry | 一緒に いっしょに = together
今にも = any moment now | とにかく = anyway | さすが = just as you’d expect | たまに = once in a while | そろそろ = soon; about time | やっと = at last | ようやく = at last | 相変わらず = as always | もちろん 勿論 = of course
全然 ぜんぜん = (not) at all | めっちゃ めちゃくちゃ 滅茶苦茶 = very; crazy (casual) | いっぱい 一杯/いっぱい = a lot; full | ちょうど = exactly; just | 特に = especially | 例えば たとえば = for example | かなり = quite; fairly
いくら = how much | いくつ = how many; how old | いつ = when | どこ = where | どれ = which one | どの = which | どう = how | どんな = what kind of | どちら = which; where (polite) | どなた = who (polite) | こちら = here; this way (polite)
そちら = there; that way (polite) | あちら = over there (polite) | こっち = here; this way | そっち = there; that way | あっち = over there | あれ = that one (over there) | あの = that (over there) | その = that | この = this
これ = this | それ = that; it | ここ = here | そこ = there | あそこ = over there | そう = so; that way | こう = like this | ああ = oh; like that | こんな = this kind of | そんな = that kind of | あんな = that kind of

時 とき = when; time | 頃 ころ = around (a time); when | 主人 = husband; master | 客 = guest; customer | お客さん = guest; customer | お客様 = customer (respectful) | 相手 = the other person; partner | 仲間 = companion; friend
私 わたし = I; me | 僕 ぼく = I; me (male) | 俺 おれ = I; me (male, casual) | お前 おまえ = you (rough) | 君/きみ = you (familiar) | 彼 = he; boyfriend | 彼女 = she; girlfriend | 自分 = oneself; self | 他人 = other people; stranger
皆 みんな みな = everyone | 皆さん みなさん = everyone (polite) | 奴 やつ = guy; thing (rough) | 携帯 = mobile phone | 肉 = meat | 信号 = traffic light; signal | 食堂 = cafeteria; dining hall | 熱 = fever; heat | 風邪 = a cold
形 = shape; form | 横 = side; beside | 間/あいだ = between; while | 間/ま = time; pause | 番 = turn; number | 他/ほか ほか 外/ほか = other; another | 以上 = or more; above | 以下 = or less; below | 以外 = except; other than
以内 = within | 最低 = the lowest; the worst | 最高 = the best; the highest | はず 筈 = should be; expected to | わけ 訳/わけ = reason; case | ため 為 = for; because of | まま = as it is | せい = fault; because of
おかげ お陰 お蔭 = thanks to | 通り/とおり とおり = street; as (told) | たび 度/たび = every time | 休み = day off; break | 会計 お会計 = the bill; accounting | 中止 = cancellation | 発表 = announcement; presentation | 見学 = a visit to learn; tour
運転 = driving | 一番/いちばん 1番/いちばん いちばん = the most; number one | 普段 ふだん = usually; usual | うち = home; inside | 家/いえ 家/うち = house; home | 気 = feeling; mind | 気分 = mood; feeling | 調子 = condition; way | 都合 = convenience; circumstances
用事 = things to do; errand | 用 = something to do; use | 予定 = plan; schedule | 約束 = promise; appointment | 問題 = problem; question | 言葉 = word; language | 話 = talk; story | 場合 = case; if | 方/ほう ほう = direction; the … one
方/かた = person (polite); way | 側/がわ = side | 側/そば そば = beside; near | 辺 = area | 隣 となり = next to; next door | 向こう = over there; the other side | 奥 = the back; inner part | 裏 = the back; reverse side | 表/おもて = front; surface
中/なか なか = inside; in | 上/うえ = on; above | 下/した = under; below | 前/まえ = in front; before | 後ろ = behind; back | 後/あと あと = after; later | 近く = near; nearby | 先/さき = ahead; first | 次 = next | 最初 = beginning; first
最後 = end; last | 途中 = on the way; halfway | 将来 = future | 全部 = all; everything | 全て すべて = all; everything | 人/ひと = person; people | 子/こ = child | 電気 = electricity; light | 電話 = phone; phone call | 荷物 = luggage; bags
道 = road; way | 角/かど = corner | 駅 = station | 店 = shop; store | 頭/あたま = head | 背/せ = height; back | お腹 腹 おなか = stomach; belly | 腰 = lower back; waist | 足 脚 = foot; leg | 手 = hand | 色 = color | 味 = taste; flavor
給料 = salary; pay | 休日 = day off; holiday | 無料 = free (of charge) | 有料 = paid; not free | 営業 = open for business; sales | 太陽 = the sun | 月/つき = the moon; month | 星 = star | 川 = river | 山/やま = mountain | 木/き = tree; wood
牛 = cow; cattle | 犬 = dog | 猫 = cat | 魚 = fish | ご飯 ごはん = rice; meal | 弁当 お弁当 = boxed lunch | 漫画 マンガ = manga; comic | 番組 = TV program | 漢字 = kanji | 町 = town | 街 = town; city streets | 国/くに = country | 世界 = world
社会 = society | 平和 = peace | 履歴書 = résumé; CV | 締め切り 締切 = deadline | 資料 = materials; documents | 書類 = documents; papers | 振込 振り込み = bank transfer | 連絡 = contact; getting in touch | 相談 = advice; consultation
我慢 = patience; putting up with | 反省 = thinking over one’s mistakes | 引っ越し 引越し = moving (house) | 部長 = department manager | 看護師 = nurse | 医者 = doctor | 先輩 = senior (at school, work) | 後輩 = junior (at school, work)
上司 = boss | 恋人 = boyfriend; girlfriend | 嘘 うそ ウソ = lie | 昼 = noon; daytime | 夕方 = evening; late afternoon | 晩 = evening; night | 昔 むかし = long ago; the past | 音 = sound | 声 = voice | 体 身体/からだ = body
値段 = price | 用意 = preparation | 会議 = meeting | 家族 = family | 両親 = parents | 奥さん = wife | 店員 = shop assistant | 警官 = police officer | 携帯電話 = mobile phone | 大学 = university | 会社 = company | 庭 = garden; yard
床/ゆか = floor | 封筒 = envelope | 鞄 かばん カバン バッグ = bag | 葉 = leaf | 草 = grass | 虫 = insect; bug | 島 = island | 席 = seat | 机 = desk | 外/そと = outside | 内/うち = inside | 数/かず = number | 量 = amount; quantity | 迷惑 = trouble; nuisance
体調 = physical condition | 具合 = condition; how one feels | 天気 = weather | 匂い 臭い/におい = smell | お土産 おみやげ = souvenir; gift | お祭り 祭り = festival | 気温 = temperature | 予約 = reservation; booking | 支払い = payment
よろしく 宜しく = please treat me well | 半分 = half | 倍 = twice; times | 当たり前 = natural; of course | 一人 ひとり = one person; alone | 二人 ふたり = two people | 大人 = adult | 子供 子ども こども = child; children | 赤ちゃん = baby
明ける = to dawn; to end (a period) | 汚す = to make dirty | 大勢 = many people | 辺り = area; around | 通る = to pass; to go through | 行う = to do; to hold (an event) | 土地 = land | 人間 = human being | 力/ちから = power; strength | 生ビール = draft beer
先生方 = teachers (respectful) | 大きすぎる = to be too big | 小さすぎる = to be too small | 待ち合わせ = meeting up (as arranged) | 待ち合わせる = to meet up (as arranged) | 以前 = before; in the past | 留守 = being out (not at home) | 飼う = to keep (a pet) | 人混み 人ごみ = crowd | あの方 = that person (polite)
その方 = that person (polite) | 花束 = bouquet | 評判 = reputation | 満開 = full bloom | 物価 = prices | 頼りになる = to be reliable | 場合による = it depends | 何度も 何回も = many times | 市場 = market | 一生 = whole life | 試しに = as a try | 立場 = position; standpoint | 息 = breath | 字 = letter; handwriting
髪 = hair | 顔 = face | 首 = neck | 力強い = powerful | 生える = to grow (hair, plants) | 冷める = to get cold | 冷やす = to chill | 温める 暖める = to warm up | 手に入る = to be obtained; to get | 日にち = date | 桜 = cherry blossoms; cherry tree | 紅葉/こうよう 紅葉/もみじ = autumn leaves | 相撲 = sumo
しまう 仕舞う = to put away; to finish | 直す = to fix; to correct | 譲る = to give up (a seat); to hand over | あの人 = that person; he or she | 帰る = to go home; to return | いけない = no good; must not | 忙しい = busy
久しぶり ひさしぶり = after a long time | ただいま 只今 = right now | 了解 = understanding; consent | お知らせ = notice | お勧め おすすめ お薦め = recommendation | 消しゴム = eraser
""")

# Everyday expressions, always shown whole. The dictionary splits hairs over some and lacks others.
EXPRESSIONS = _table("""
いただきます 頂きます = said before eating | ごちそうさま ごちそうさまでした ご馳走様 ご馳走様でした ご馳走さまでした = thank you for the meal | ただいま = I’m home | おかえり おかえりなさい お帰り お帰りなさい = welcome home
いってきます 行ってきます 行って来ます = I’m off; see you later | いってらっしゃい 行ってらっしゃい = see you; have a good day | おはよう おはようございます = good morning | こんにちは = hello; good afternoon | こんばんは = good evening
おやすみ おやすみなさい お休みなさい = good night | さようなら さよなら = goodbye | じゃあね じゃね またね = see you | ありがとう 有難う 有り難う = thank you | 有難うございます 有り難うございます = thank you (polite) | どうもありがとう どうもありがとうございます どうもありがとうございました = thank you very much
ごめん ごめんね ごめんなさい = I’m sorry | すみません すいません すみませんでした = excuse me; I’m sorry | 申し訳ありません 申し訳ございません 申し訳ありませんでした 申し訳ございませんでした = I’m very sorry (formal)
おめでとう おめでとうございます = congratulations | はじめまして 初めまして = nice to meet you | お疲れ様 お疲れ様です お疲れ様でした お疲れさま お疲れさまです お疲れさまでした おつかれさま おつかれさまでした = thanks for your work | お大事に おだいじに = get well soon
失礼します = excuse me (polite) | 失礼しました = I’m sorry; excuse me | どういたしまして = you’re welcome | かしこまりました = certainly (to a customer) | 承知しました 承知いたしました = understood (polite) | 了解 了解です 了解しました = understood; got it
お邪魔します おじゃまします = excuse me for coming in | お待たせしました お待たせいたしました = sorry to keep you waiting | いらっしゃいませ = welcome (in a shop) | ごめんください = hello? (at the door) | お元気ですか = how are you?
お久しぶりです お久しぶり = long time no see | お先に失礼します = goodbye (leaving first) | 気をつけて 気を付けて お気をつけて お気を付けて = take care | もしもし = hello (on the phone) | なるほど = I see
うん = yes (casual) | ううん = no (casual) | はい = yes | いいえ = no | お世話になりました = thank you for everything | お世話になっております お世話になっています = (a set greeting in business)
そうだ そうです そうだよ そうですよ そうなんです = that’s right | そうだね そうですね = that’s right; let me see | そうか そっか そうなんだ = oh, I see | そうですか そうなの そうなんですか = is that so?; I see
よろしくお願いします 宜しくお願いします よろしくお願いいたします よろしくお願い致します 宜しくお願い致します = thank you in advance; nice to meet you | お願いします お願いいたします お願い致します = please; I ask you | ありがとうございます ありがとうございました = thank you (polite)
やった = I did it!; hooray! | しまった = oh no!; damn! | ようこそ = welcome | そういえば そう言えば = come to think of it | よかったら 良かったら = if you like | あけましておめでとうございます 明けましておめでとうございます あけましておめでとう 明けましておめでとう = Happy New Year
なければならない なければなりません なければいけない なければいけません なくてはならない なくてはいけない = must; have to
できるだけ 出来るだけ = as much as possible | または 又は = or | それとも = or (in questions) | それから = and then; after that | ところが = but; however | すると = and then | なぜなら 何故なら = because | どうして = why | どうしても = no matter what
実は = actually; to tell the truth | 意外と = surprisingly | 割と = fairly; quite | 自然と = naturally | 最初に = first; at first | 最初は = at first | 最後に = last; finally | 何とか なんとか = somehow | 何となく なんとなく = somehow; for no clear reason
もう一度 = once more | もう少し = a little more | そのまま = as it is | このまま = as it is now | 今のところ = for now; so far | 今まで = until now | これから = from now on | もしかして = by any chance | もしかしたら もしかすると = maybe; possibly
""")

# These are expressions only at the start of a sentence, or as all of it: not in 休ませていただきます or 気をつけてください.
OPENING = {"ところが", "すると"}
WHOLE = set("そうだ そうです そうだよ そうですよ そうだね そうですね そうか そっか そうですか そうなんだ そうなんです そうなの そうなんですか やった しまった いただきます 頂きます ただいま おかえり お帰り おやすみ いってきます 行ってきます 行って来ます うん 了解 気をつけて 気を付けて お気をつけて お気を付けて".split())

# What a noun means as a verb with する.
WITH_DO = _table("""
勉強 = to study | 相談 = to ask for advice | 電話 = to call (by phone) | 結婚 = to get married | 離婚 = to get divorced | 卒業 = to graduate | 入学 = to enter a school | 入院 = to be hospitalized | 退院 = to leave the hospital
準備 用意 支度 = to prepare | 練習 = to practice | 復習 = to review | 予習 = to prepare for a lesson | 研究 = to research | 発表 = to announce; to present | 翻訳 = to translate | 通訳 = to interpret | 留学 = to study abroad | 旅行 = to travel
観光 = to go sightseeing | 見学 = to visit; to tour | 散歩 = to take a walk | 運動 = to exercise | 運転 = to drive | 掃除 そうじ = to clean | 洗濯 = to do the laundry | 料理 = to cook | 買い物 = to shop | 食事 = to have a meal
引っ越し 引越し = to move (house) | 手術 = to operate; to have surgery | 合格 = to pass (an exam) | 就職 = to get a job | 出発 = to leave; to depart | 到着 = to arrive | 帰国 = to return to one’s country | 帰宅 = to go home | 外出 = to go out
遅刻 = to be late | 欠席 = to be absent | 出席 = to attend | 早退 = to leave early | 放送 = to broadcast | 録音 = to record (sound) | 録画 = to record (video) | 印刷 = to print | 登録 = to register | 申請 = to apply for | 貯金 = to save money
節約 = to save; to economize | 輸入 = to import | 輸出 = to export | 生産 = to produce | 販売 = to sell | 開発 = to develop | 建設 = to build | 修理 = to repair | 交換 = to exchange | 返事 = to reply | 挨拶 = to greet | 握手 = to shake hands
デート = to go on a date | キャンセル = to cancel | コピー = to copy | メール = to email | ダウンロード = to download | 予約 = to reserve; to book | 注文 = to order | 割引 = to give a discount | 営業 = to be open for business
面接 = to interview | 残業 = to work overtime | 出張 = to go on a business trip | 転勤 = to be transferred | 退職 = to leave one’s job | 報告 = to report | 連絡 = to contact | 確認 = to check; to confirm | 参加 = to take part | 紹介 = to introduce
説明 = to explain | 案内 = to show around; to guide | 招待 = to invite | 協力 = to cooperate | 利用 使用 = to use | 変更 = to change | 中止 = to call off | 延期 = to postpone | 失敗 = to fail | 成功 = to succeed | 努力 = to make an effort
我慢 = to put up with | 遠慮 = to hold back | 心配 = to worry | 期待 = to expect; to hope for | 緊張 = to get nervous | 感謝 = to be grateful | 感動 = to be moved | 興奮 = to get excited | 満足 = to be satisfied | 後悔 = to regret
反省 = to think over one’s mistakes | 競争 = to compete | 安心 = to feel relieved | 経験 = to experience | 計画 = to plan | 怪我 けが ケガ = to get hurt | 喧嘩 けんか ケンカ = to quarrel; to fight | 故障 = to break down | 約束 = to promise
質問 = to ask a question | 妊娠 = to get pregnant | 出産 = to give birth | 生活 = to live | 仕事 = to work | 会話 = to have a conversation | 完成 = to complete; to be completed | 授業 = to hold a class | 理解 = to understand | 信用 信頼 = to trust
尊敬 = to respect | 注意 = to be careful; to warn | 無視 = to ignore | 否定 = to deny | 賛成 = to agree | 反対 = to oppose | 命令 = to order | 禁止 = to forbid | 許可 = to permit | 要求 = to demand | 提案 = to propose
提出 = to hand in | 募集 = to recruit | 応募 = to apply | 採用 = to hire; to adopt | 解決 = to solve | 判断 = to judge | 決定 = to decide | 選択 = to choose | 比較 = to compare | 分析 = to analyze | 調査 = to investigate | 検査 = to examine
検索 = to search | 観察 = to observe | 想像 = to imagine | 予想 = to expect; to predict | 記録 = to record | 記憶 = to remember | 暗記 = to memorize | 発見 = to discover | 発明 = to invent | 発展 発達 = to develop | 発生 = to occur
増加 = to increase | 減少 = to decrease | 変化 = to change | 成長 = to grow | 進歩 = to make progress | 影響 = to affect | 関係 = to be related | 存在 = to exist | 実現 = to come true | 実行 実施 = to carry out | 開始 = to start | 終了 = to end
継続 = to continue | 停止 = to stop | 移動 = to move | 移転 = to move (premises) | 通過 = to pass through | 往復 = to go and come back | 駐車 = to park | 停車 = to stop (train, car) | 乗車 = to get on | 下車 = to get off | 衝突 = to collide
逮捕 = to arrest | 死亡 = to die | 誕生 = to be born | 世話 = to look after | 看病 = to nurse | 治療 = to treat (an illness) | 診察 = to examine (a patient) | 注射 = to give an injection | 呼吸 = to breathe | 昼寝 = to take a nap | 寝坊 = to oversleep
化粧 = to put on makeup | 入浴 = to take a bath | 乾杯 = to make a toast | 喫煙 = to smoke | 禁煙 = to stop smoking | 外食 = to eat out | 自炊 = to cook for oneself | 宿泊 = to stay (at a hotel) | 滞在 = to stay | 歓迎 = to welcome
応援 = to cheer for; to support | 優勝 = to win (a championship) | 勝利 = to win | 集中 = to concentrate | 挑戦 = to take on a challenge | 工夫 = to find a better way | 苦労 = to have a hard time | 油断 = to let one’s guard down | 混乱 = to be confused
誤解 = to misunderstand | 勘違い = to be mistaken | 恋 = to fall in love | 告白 = to confess (one’s love) | 失恋 = to have one’s heart broken | 浮気 = to cheat (on a partner) | 婚約 = to get engaged | 通勤 = to commute (to work) | 通学 = to go to school
進学 = to go on to higher education | 転校 = to change schools | 転職 = to change jobs | 退学 = to leave school | 休憩 = to take a break | 担当 = to be in charge of | 管理 = to manage | 経営 = to run (a business) | 指導 = to coach; to guide
教育 = to educate | 訓練 = to train | 指示 = to instruct | 指定 = to specify | 設定 = to set up | 設置 = to install | 保存 = to save; to keep | 保護 = to protect | 削除 = to delete | 入力 = to enter; to type in | 送信 = to send | 受信 = to receive
返信 = to reply | 投稿 = to post | 更新 = to update; to renew | 接続 = to connect | 操作 = to operate | 配達 = to deliver | 発送 = to ship | 郵送 = to mail | 購入 = to buy | 請求 = to bill; to claim | 返却 = to return | 返品 = to return (goods)
寄付 = to donate | 投資 = to invest | 両替 = to change money | 計算 = to calculate | 作成 = to make; to write up | 製造 = to manufacture | 制作 = to produce | 出版 = to publish | 演奏 = to perform (music) | 出演 = to appear (on stage, TV)
展示 = to display | 放置 = to leave as it is | 報道 = to report (news) | 宣伝 = to advertise | 交際 = to go out with | 訪問 = to visit | 対応 = to deal with | 議論 = to discuss; to argue | 討論 = to debate | 主張 = to insist | 説得 = to persuade
交渉 = to negotiate | 契約 = to sign a contract | 保証 = to guarantee | 証明 = to prove | 維持 = to maintain | 改善 = to improve | 修正 訂正 = to correct | 整理 = to put in order | 処理 = to deal with | 破壊 = to destroy | 攻撃 = to attack
防止 予防 = to prevent | 救助 = to rescue | 避難 = to evacuate | 脱出 = to escape | 抵抗 = to resist | 感心 = to be impressed | 感激 = to be deeply moved | 失望 = to be disappointed | 絶望 = to despair | 嫉妬 = to be jealous | 同情 = to sympathize
共感 = to relate to | 自慢 = to boast | おしゃべり お喋り = to chat | お辞儀 = to bow | 拍手 = to clap | 合図 = to signal | くしゃみ = to sneeze | 咳 せき = to cough | あくび = to yawn | 徹夜 = to stay up all night | 夜更かし = to stay up late
検討 = to consider | 意識 = to be aware of | 無理 = to overdo it | 損 = to lose out | 得 = to gain | 活躍 = to do very well | 活動 = to be active | 行動 = to act | 作業 = to work | 反応 = to react | 回復 = to recover | 低下 = to drop | 上昇 = to rise
拡大 = to expand | 共有 = to share | 用心 = to be careful | お願い = to ask (a favor) | 失礼 = to be rude | 邪魔 じゃま = to get in the way; to disturb | 承知 = to be aware of; to agree | 了解 = to understand | 拝見 = to look at (humble)
びっくり = to be surprised | がっかり = to be disappointed | ゆっくり = to take one’s time | のんびり = to take it easy | しっかり = to pull oneself together | はっきり = to be clear | すっきり = to feel refreshed | イライラ いらいら = to be irritated
ドキドキ どきどき = to be nervous; to be excited | ワクワク わくわく = to be excited | ぼんやり = to be absent-minded | うっかり = to be careless | 早起き = to get up early | 長生き = to live long | 日焼け = to get a tan | 立ち読み = to read in the shop
値上げ = to raise prices | 値下げ = to lower prices | 寝不足 = to be short of sleep | お祝い = to celebrate | 真似 まね マネ = to imitate | 噂 うわさ = to gossip | 贅沢 ぜいたく = to live in luxury | 病気 = to be ill | 下痢 = to have diarrhea | 骨折 = to break a bone
ガタガタ がたがた = to rattle | キョロキョロ きょろきょろ = to look around | キラキラ きらきら = to sparkle | ゴロゴロ ごろごろ = to laze around | ザラザラ ざらざら = to feel rough | つるつる ツルツル = to be smooth | ニヤニヤ にやにや = to grin | ニコニコ にこにこ = to smile | ピカピカ ぴかぴか = to shine
ベタベタ べたべた = to be sticky | ハラハラ はらはら = to be on edge | アップ = to upload; to go up | アドバイス = to give advice | アピール = to appeal; to show off | アルバイト バイト = to work part-time | イメージ = to imagine | インタビュー = to interview | オープン = to open
カンニング = to cheat (on a test) | ガイド = to guide | キス = to kiss | キャンプ = to camp | ゴール = to reach the goal | サイン = to sign | ショッピング = to go shopping | ジャンプ = to jump | ジョギング = to go jogging | スケート = to skate | スタート = to start | ストップ = to stop
スリップ = to skid | タッチ = to touch | ダンス = to dance | チェック = to check | チェンジ = to change | テスト = to test | デザイン = to design | トレーニング = to train | ノック = to knock | ハイキング = to go hiking | パンク = to get a flat tire | ヒット = to be a hit | プリント = to print
プレゼント = to give (as a present) | プロポーズ = to propose (marriage) | ミス = to make a mistake | メモ = to make a note of | リード = to lead | リクエスト = to request | レンタル = to rent | ロック = to lock | リラックス = to relax | ドライブ = to go for a drive | ダイエット = to be on a diet | チャレンジ = to take on a challenge
愛用 = to use regularly | 悪化 = to get worse | 圧倒 = to overwhelm | 安定 = to become stable | 暗殺 = to assassinate | 依頼 = to request; to ask | 意図 = to intend | 意味 = to mean | 異動 = to be transferred | 移住 = to move (to another country) | 違反 = to break (a rule) | 遺伝 = to be hereditary
一致 = to agree; to match | 引退 = to retire | 引用 = to quote | 運営 = to run; to manage | 運行 = to run (trains, buses) | 運用 = to make use of | 延滞 = to be overdue | 延長 = to extend | 援助 = to help; to support | 演技 = to act | 演出 = to direct (a play) | 演説 = to give a speech | 汚染 = to pollute
応答 = to answer | 応用 = to apply; to put to use | 横断 = to cross | 恩返し = to repay a kindness | 下降 = to go down | 加工 = to process | 加速 = to speed up | 加入 = to join | 家出 = to run away from home | 会見 = to hold a press conference | 解雇 = to fire; to dismiss | 解散 = to break up
解釈 = to interpret | 解除 = to cancel; to lift | 解消 = to resolve | 解説 = to explain | 解放 = to set free | 解約 = to cancel (a contract) | 回収 = to collect | 回転 = to rotate | 回答 解答 = to answer | 改正 = to amend | 改造 = to remodel | 改良 = to improve | 開会 = to open (a meeting) | 開催 = to hold (an event)
開店 = to open (a shop) | 開放 = to open (to the public) | 該当 = to fall under | 拡張 = to expand | 獲得 = to win; to obtain | 確信 = to be certain of | 確定 = to be settled | 確保 = to secure | 確立 = to establish | 覚悟 = to be prepared for | 学習 = to study; to learn | 活用 = to make good use of | 乾燥 = to dry out
完了 = to finish | 感染 = to be infected | 換気 = to let in fresh air | 監視 = to keep watch on | 監督 = to supervise; to direct | 緩和 = to ease; to relax | 観賞 鑑賞 = to enjoy (art, a view) | 関連 = to be related | 企画 = to plan | 希望 = to hope for | 棄権 = to abstain; to withdraw | 機能 = to function
帰省 = to visit one’s hometown | 規制 = to regulate | 記入 = to fill in | 記念 = to commemorate | 起床 = to get up | 休業 = to be closed | 休息 休養 = to rest | 吸収 = to absorb | 急増 = to increase rapidly | 救援 = to rescue | 居住 = to live (in a place) | 拒否 = to refuse | 供給 = to supply | 協議 = to discuss
強化 = to strengthen | 強制 強要 = to force | 脅迫 = to threaten | 勤務 = to be on duty; to work | 区別 識別 = to tell apart | 苦心 = to take great pains | 掲載 = to publish (in a magazine) | 掲示 = to post (a notice) | 携帯 = to carry with one | 経由 = to go via | 警戒 = to be on guard | 警告 = to warn
激励 奨励 = to encourage | 決意 決心 = to make up one’s mind | 決断 = to decide | 結合 = to combine | 結成 = to form (a group) | 結論 = to conclude | 建築 = to build | 献血 = to donate blood | 減速 = to slow down | 限定 = to limit | 固定 = to fix in place | 孤立 = to be isolated | 雇用 = to employ
後始末 = to clean up afterwards | 交代 = to take turns; to take over | 交流 = to mix with (people) | 公開 = to open to the public | 公演 = to perform | 公表 = to make public | 口論 = to argue | 向上 = to improve | 広告 = to advertise | 抗議 = to protest | 拘束 = to restrain | 構成 = to make up | 考慮 = to take into account
肯定 = to affirm | 行進 = to march | 講演 = to give a talk | 講義 = to lecture | 降伏 = to surrender | 合意 = to agree | 合計 = to add up | 合流 = to join up | 克服 = to overcome | 困惑 = to be puzzled | 差別 = to discriminate | 再会 = to meet again | 再開 = to start again | 再生 = to play (a recording)
採点 = to grade (a test) | 栽培 = to grow (plants) | 削減 = to cut; to reduce | 作曲 = to compose (music) | 作動 = to work; to operate | 錯覚 = to have the illusion | 撮影 = to film; to photograph | 雑談 = to chat | 参照 = to refer to | 仕送り = to send money (to family) | 司会 = to host (a show) | 始末 = to deal with
思考 = to think | 指揮 = to conduct; to command | 指摘 = to point out | 支援 支持 = to support | 支配 = to rule | 支出 = to spend | 飼育 = to raise (animals) | 持参 = to bring along | 持続 = to last | 自覚 = to be aware of | 自殺 = to kill oneself | 自立 = to become independent | 辞職 辞任 = to resign
辞退 = to decline | 執筆 = to write | 実験 = to experiment | 実践 = to put into practice | 謝罪 = to apologize | 借金 = to borrow money | 主演 = to star in | 取材 = to gather news; to interview | 取得 = to obtain | 手入れ = to look after; to maintain | 手配 = to arrange | 受験 = to take an entrance exam
収穫 = to harvest | 修了 = to complete (a course) | 集会 = to hold a gathering | 集合 = to gather | 充実 = to be full and rewarding | 従事 = to be engaged in | 渋滞 = to be jammed (traffic) | 重視 = to think important | 祝福 = to bless | 縮小 = to reduce | 出勤 = to go to work | 出血 = to bleed | 出現 登場 = to appear
出場 = to take part (in an event) | 出世 = to succeed; to be promoted | 出力 = to output | 循環 = to circulate | 処分 = to get rid of | 処置 = to treat | 処罰 = to punish | 所属 = to belong to | 所有 = to own | 署名 = to sign | 除外 = to exclude | 商売 = to do business | 承諾 承認 了承 = to agree to; to approve
昇進 = to be promoted | 消化 = to digest | 消火 = to put out a fire | 消毒 = to disinfect | 消費 = to consume | 消滅 = to disappear | 象徴 = to symbolize | 上映 = to show (a film) | 上演 = to stage (a play) | 上京 = to go to Tokyo | 上陸 着陸 = to land | 譲歩 = to make concessions | 信仰 = to believe in
侵入 = to break in; to invade | 審査 = to judge; to examine | 振動 = to vibrate | 申告 = to declare; to report | 診断 = to diagnose | 進化 = to evolve | 進行 = to proceed | 進出 = to expand into | 推進 促進 = to promote | 推薦 = to recommend | 推測 推定 推理 = to infer; to guess | 水泳 = to swim | 制限 = to restrict
征服 = to conquer | 成熟 = to mature | 成立 = to come into being | 整備 = to maintain; to service | 正解 = to answer correctly | 清掃 = to clean | 生存 = to survive | 製作 = to produce | 静止 = to stand still | 接近 = to approach | 接触 = to come into contact | 接待 = to entertain (guests) | 設計 = to design
設立 創立 = to found | 説教 = to lecture; to scold | 占領 = to occupy | 宣言 = to declare | 専攻 = to major in | 戦争 = to go to war | 選挙 = to elect | 選定 = to select | 前進 = to move forward | 組織 = to organize | 創作 創造 = to create | 喪失 = to lose | 想定 = to assume | 捜査 = to investigate (a crime)
捜索 = to search for | 操縦 = to pilot; to operate | 相続 = to inherit | 装飾 = to decorate | 送金 = to send money | 測定 測量 = to measure | 尊重 = to respect | 妥協 = to compromise | 体験 = to experience | 体操 = to do gymnastics | 対決 = to confront | 対抗 = to compete with | 対処 = to deal with
対立 = to be opposed | 対話 = to talk with | 待機 = to stand by | 退治 = to get rid of | 代行 代理 = to act for | 代表 = to represent | 大騒ぎ = to make a great fuss | 達成 = to achieve | 脱退 = to leave (a group) | 脱落 = to drop out | 短縮 = to shorten | 団結 = to unite | 断言 = to assert | 断定 = to conclude
断念 = to give up | 暖房 = to heat (a room) | 冷房 = to cool (a room) | 蓄積 = to build up | 窒息 = to suffocate | 着手 = to get started on | 中継 = to broadcast live | 中断 = to interrupt | 中退 = to drop out (of school) | 中毒 = to be poisoned | 抽選 = to draw lots | 注目 = to pay attention to | 彫刻 = to carve
調整 調節 = to adjust | 調理 = to cook | 調和 = to harmonize | 超過 = to exceed | 長持ち = to last long | 沈没 = to sink | 沈黙 = to fall silent | 墜落 = to crash (a plane) | 追加 = to add | 追及 = to press (for an answer) | 追求 = to pursue | 追跡 = to chase | 追放 = to banish | 通行 = to pass through
通信 = to communicate | 通知 = to notify | 通話 = to talk on the phone | 停滞 = to stagnate | 停電 = to have a power cut | 定義 = to define | 定着 = to take root | 提供 = to provide | 適応 = to adapt | 適用 = to apply | 徹底 = to do thoroughly | 撤回 = to withdraw | 展開 = to unfold; to develop | 転居 = to move (house)
点検 = to inspect | 伝達 = to convey | 登校 = to go to school | 登山 = to climb mountains | 倒産 破産 = to go bankrupt | 凍結 冷凍 = to freeze | 投票 = to vote | 搭乗 = to board (a plane) | 当選 = to be elected; to win | 統一 = to unify | 統合 = to integrate | 統治 = to govern | 到達 = to reach | 討議 = to discuss
逃走 逃亡 = to run away | 動揺 = to be shaken | 同意 = to agree | 同感 = to feel the same | 同居 = to live together | 導入 = to introduce; to bring in | 独占 = to monopolize | 独立 = to become independent | 読書 = to read books | 突破 = to break through | 納得 = to be convinced; to accept | 入場 = to enter (a venue)
入国 = to enter a country | 入社 = to join a company | 入手 = to get hold of | 入賞 = to win a prize | 認識 = to recognize | 燃焼 = to burn | 派遣 = to send; to dispatch | 破損 = to be damaged | 破裂 = to burst | 廃止 = to abolish | 排除 = to remove; to exclude | 敗北 = to be defeated | 配置 = to station; to arrange
配布 = to hand out | 配慮 = to be considerate | 倍増 = to double | 売買 = to buy and sell | 爆発 = to explode | 発音 = to pronounce | 発揮 = to show (one’s ability) | 発掘 = to dig up | 発言 = to speak (in a meeting) | 発行 = to issue; to publish | 発信 = to send out | 発電 = to generate electricity | 発熱 = to have a fever
発売 = to go on sale | 判定 = to judge | 判明 = to become clear | 反映 反射 = to reflect | 反抗 = to rebel | 反発 = to push back | 反論 = to argue against | 繁栄 = to prosper | 非難 批判 = to criticize | 匹敵 = to equal | 疲労 = to be tired | 飛行 = to fly | 微笑 = to smile | 表現 = to express | 表示 = to show; to display
表彰 = to give an award to | 評価 = to rate; to value | 描写 = to depict | 普及 = to spread; to become common | 負担 = to bear (a cost) | 負傷 = to be injured | 侮辱 = to insult | 封鎖 = to block off | 復活 = to come back; to revive | 復帰 = to return (to work) | 服用 = to take (medicine) | 沸騰 = to boil | 分解 = to take apart
分割 = to divide up | 分担 = to share (work) | 分布 = to be distributed | 分別 = to sort (garbage) | 分離 = to separate | 分類 = to classify | 分裂 = to split | 噴火 = to erupt | 閉鎖 = to close down | 閉店 = to close (a shop) | 別居 = to live apart | 変形 = to change shape | 変身 = to transform | 変動 = to fluctuate
編集 = to edit | 返済 = to pay back | 返還 = to give back | 弁解 言い訳 = to make excuses | 弁護 防衛 = to defend | 弁償 = to pay for (damage) | 保管 = to keep; to store | 保留 = to put on hold | 補給 = to supply | 補充 = to refill | 補助 = to assist | 包囲 = to surround | 包装 = to wrap | 奉仕 = to serve
崩壊 = to collapse | 放火 = to set fire to | 放棄 = to abandon | 冒険 = to go on an adventure | 妨害 = to obstruct | 貿易 = to trade | 没頭 = to be absorbed in | 無駄遣い = to waste (money) | 矛盾 = to contradict | 面会 面談 = to meet; to see | 目撃 = to witness | 優先 = to give priority to | 輸送 = to transport
誘拐 = to kidnap | 誘導 = to guide | 誘惑 = to tempt | 予告 = to give notice of | 予測 予言 = to predict | 予定 = to plan; to be scheduled | 要請 要望 = to request | 養成 = to train | 抑制 = to restrain | 来日 = to come to Japan | 落下 = to fall | 離陸 = to take off (a plane) | 立候補 = to run for (election)
留守番 = to look after the house | 両立 = to do both well | 療養 = to recuperate | 恋愛 = to be in love | 連続 = to happen in a row | 連想 = to be reminded of | 朗読 = to read aloud | 浪費 = to waste | 論争 = to dispute | 和解 = to make up; to settle | 一周 = to go around | 刺激 = to stimulate | 収集 = to collect
習得 = to master | 消耗 = to use up | 助言 = to advise | 侵略 = to invade | 制御 = to control | 貯蓄 = to save (money) | 伝言 = to leave a message | 平均 = to average | 値引き = to give a discount | 値上がり = to go up in price | 値下がり = to go down in price | 乗り換え = to change (trains) | 話し合い = to discuss
歯磨き = to brush one’s teeth | 暴露 = to reveal | 前払い = to pay in advance | 労働 = to work | 老化 = to age | 流行 = to be in fashion | 墓参り = to visit a grave | 日帰り = to go and return the same day | 花見 お花見 = to go cherry blossom viewing | 見合い お見合い = to meet for an arranged marriage
一人暮らし = to live alone | 共存 = to coexist | 合併 = to merge | 重複 = to overlap | 上達 = to improve; to get better at | 暗算 = to do sums in one’s head | 旅 = to travel | 熱中 夢中 = to be absorbed in | 感電 = to get an electric shock | 運搬 = to carry | 演習 = to do exercises
""")

# Verbs that mean little without their noun. With these the dictionary's phrase is taken, if it has one.
LIGHT = set("かける 掛ける かかる 掛かる 引く ひく 差す さす つく 吐く 着く つける 付ける 点ける 取る とる 立つ 立てる たてる かく 掻く 打つ 張る 覚める 空く 沸かす 覚ます 建てる 踏む 結ぶ".split())

# A noun, its particle and a verb: what the verb means there.
PAIRS = _table("""
電話をかける 電話を掛ける = to make (a phone call) | 電話がかかる 電話が掛かる = to come in (a phone call) | 電話に出る = to answer (the phone) | 電話を切る = to hang up (the phone) | 眼鏡をかける めがねをかける メガネをかける メガネを掛ける 眼鏡を掛ける = to put on (glasses)
鍵をかける 鍵を掛ける カギをかける = to lock | 声をかける 声を掛ける = to call out to; to talk to | 迷惑をかける 迷惑を掛ける ご迷惑をかける ご迷惑を掛ける 心配をかける ご心配をかける 苦労をかける 負担をかける = to cause (trouble, worry)
時間をかける お金をかける 手間をかける 金をかける = to spend (time, money) | 時間がかかる 時間が掛かる お金がかかる 手間がかかる 金がかかる 費用がかかる = to take (time, money) | 掃除機をかける = to vacuum | アイロンをかける = to iron | 音楽をかける 曲をかける レコードをかける = to play (music)
ソースをかける 醤油をかける 塩をかける ドレッシングをかける タレをかける 水をかける お湯をかける = to pour on | エンジンをかける = to start (an engine) | 布団をかける 毛布をかける = to cover with | 病気にかかる 風邪にかかる インフルエンザにかかる = to catch (an illness) | 医者にかかる = to see (a doctor)
風邪を引く 風邪をひく かぜをひく = to catch (a cold) | 辞書を引く 辞書をひく = to look up in (a dictionary) | 線を引く = to draw (a line) | くじを引く = to draw (a lottery ticket) | 椅子を引く = to pull out (a chair)
傘を差す 傘をさす かさをさす 日傘を差す 日傘をさす = to put up (an umbrella) | 目薬を差す 目薬をさす = to put in (eye drops) | 嘘をつく うそをつく ウソをつく 嘘を吐く = to tell (a lie) | ため息をつく = to sigh | 電気がつく 明かりがつく テレビがつく 火がつく = to come on; to light
席につく 席に着く = to take (a seat) | 電気をつける テレビをつける エアコンをつける 明かりをつける ライトをつける 暖房をつける 冷房をつける ストーブをつける スイッチをつける クーラーをつける 火をつける 電気を点ける 火を点ける = to turn on; to light | 日記をつける = to keep (a diary)
電気を消す テレビを消す エアコンを消す 明かりを消す ライトを消す 暖房を消す 冷房を消す ストーブを消す クーラーを消す = to turn off | 火を消す ろうそくを消す = to put out | 電源を切る スイッチを切る = to turn off | 電源を入れる スイッチを入れる = to turn on
味をつける = to add (flavor) | 身につける 身に付ける 身に着ける = to learn; to wear | 名前をつける 名前を付ける = to give (a name) | 予約を取る = to make (a reservation) | 休みを取る 休暇を取る 有給を取る = to take (time off) | メモを取る ノートを取る = to take (notes) | 年を取る 歳を取る 年をとる 歳をとる = to get (older)
資格を取る 免許を取る 許可を取る ビザを取る = to get | 連絡を取る 連絡をとる = to get in (touch) | 睡眠を取る 睡眠をとる 休憩を取る 休憩をとる 休息を取る = to get (sleep, rest) | 場所を取る 場所をとる = to take up (space) | 責任を取る 責任をとる = to take (responsibility)
音を立てる = to make (a noise) | 計画を立てる 予定を立てる 目標を立てる = to make (a plan) | 腹が立つ = to get angry | 腹を立てる = to get angry | 汗をかく = to sweat | いびきをかく = to snore | 恥をかく = to be embarrassed | あぐらをかく = to sit cross-legged
シャワーを浴びる = to take (a shower) | 写真を撮る 写真をとる = to take (a photo) | 薬を飲む = to take (medicine) | お腹が空く 腹が空く おなかが空く お腹がすく おなかがすく = to get empty (be hungry) | 喉が渇く のどが渇く 喉がかわく のどがかわく 喉が乾く のどが乾く = to get dry (be thirsty)
お腹を壊す おなかを壊す = to upset (one’s stomach) | 席が空く 部屋が空く 時間が空く = to become free | お茶を入れる コーヒーを入れる お茶を淹れる コーヒーを淹れる 紅茶を入れる = to make (tea, coffee) | 試験を受ける テストを受ける = to take (an exam) | 授業を受ける 講義を受ける = to take (a class)
試験に落ちる テストに落ちる 大学に落ちる = to fail | 店がしまう ドアがしまう 窓がしまう 門がしまう 戸がしまう = to close | 実がなる = to grow (on a tree) | 結婚式を挙げる = to hold (a wedding) | 例を挙げる = to give (an example) | 手を挙げる 手を上げる 手をあげる = to raise (one’s hand) | 宿題を出す レポートを出す 書類を出す 願書を出す = to hand in | 手紙を出す はがきを出す 葉書を出す = to send (a letter)
声を出す 大声を出す = to use (one’s voice) | ごみを出す ゴミを出す = to take out (the garbage) | 熱を出す = to run (a fever) | 熱が出る = to get (a fever) | 熱がある = to have (a fever) | 元気を出す = to cheer up | 本を出す = to publish | 結論を出す 答えを出す = to come to (an answer)
会議に出る 授業に出る 試合に出る 大会に出る 式に出る 結婚式に出る = to attend; to take part in | テレビに出る 映画に出る 番組に出る = to appear on | 大学を出る 高校を出る 学校を出る = to graduate from; to leave | 約束を守る 秘密を守る = to keep | 規則を守る ルールを守る 法律を守る 時間を守る = to follow; to keep to
約束を破る = to break (a promise) | 道に迷う = to lose (one’s way) | 夢を見る = to have (a dream) | 話を聞く 音楽を聞く 歌を聞く ラジオを聞く 曲を聞く = to listen to | 道を聞く = to ask (the way) | 質問をする 質問する = to ask (a question) | 時計をする マスクをする 指輪をする ネックレスをする ネクタイをする 手袋をする = to wear
匂いがする 臭いがする いい匂いがする 香りがする = to smell | 味がする = to taste | 音がする 声がする 物音がする = to be heard | 頭痛がする 吐き気がする めまいがする 寒気がする = to have; to feel | 友達ができる 彼女ができる 彼氏ができる 恋人ができる = to get; to make | 子供ができる 子どもができる 赤ちゃんができる = to be expecting
手を貸す = to lend (a hand) | 顔を出す = to show (one’s face) | 口を出す = to interfere | 注射を打つ 注射をうつ = to give; to get | メールを打つ = to type | 目を覚ます = to wake up | お湯を沸かす = to boil (water) | 帽子をかぶる 帽子を被る = to put on (a hat) | シートベルトを締める ネクタイを締める = to fasten; to tie
電車が空く 道が空く 店が空く バスが空く = to become less crowded | 電車が混む 道が混む 店が混む = to be crowded | 仕事につく 仕事に就く = to get (a job) | 気温が上がる 値段が上がる 物価が上がる 成績が上がる = to go up | 気温が下がる 値段が下がる 成績が下がる 熱が下がる = to go down | スポーツをやる テニスをやる サッカーをやる 野球をやる = to play
テニスをする サッカーをする 野球をする ゲームをする トランプをする バスケをする バスケットボールをする = to play | ゲームをやる = to play | アルバイトをする バイトをする 仕事をする = to do; to work | けがをする 怪我をする ケガをする = to get (hurt) | 病気になる = to get (ill) | 顔をする = to have (a look on one’s face)
お金を下ろす お金をおろす 貯金を下ろす = to withdraw | 子供を産む 赤ちゃんを産む 子供を生む = to give birth to | 犬を飼う 猫を飼う ペットを飼う = to keep (a pet) | 布団を敷く = to lay out (a futon) | ひげを剃る = to shave | 歯を磨く = to brush (one’s teeth) | 髪を洗う = to wash | 靴を磨く = to polish
""")
