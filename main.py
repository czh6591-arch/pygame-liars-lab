import pygame
import random
import sys

pygame.init()

SCREEN_WIDTH = 800
SCREEN_HEIGHT = 608
FPS = 60

WHITE = (255, 255, 255)
BLACK = (0, 0, 0)
RED = (255, 0, 0)
GREEN = (0, 255, 0)
BLUE = (0, 0, 255)
GRAY = (128, 128, 128)
DARK_GRAY = (64, 64, 64)
LIGHT_GRAY = (200, 200, 200)
GOLD = (255, 215, 0)
BROWN = (139, 69, 19)

screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
pygame.display.set_caption("Liar's Bar - 骗子酒吧")
clock = pygame.time.Clock()

def get_chinese_font(size):
    chinese_fonts = [
        "microsoftyahei",
        "simhei",
        "simsun",
        "msyh",
        "stkaiti",
        "fangsong",
        "youyuan",
        "STSong",
        "PingFang SC",
        "Heiti SC",
        "Arial Unicode MS"
    ]
    
    for font_name in chinese_fonts:
        try:
            font = pygame.font.SysFont(font_name, size)
            test_surface = font.render("测试", True, BLACK)
            if test_surface.get_width() > 0:
                return font
        except:
            continue
    
    return pygame.font.Font(None, size)

font_large = get_chinese_font(72)
font_medium = get_chinese_font(48)
font_small = get_chinese_font(36)
font_tiny = get_chinese_font(24)

CARD_VALUES = ['J', 'Q', 'K', 'Joker']


class Button:
    def __init__(self, x, y, width, height, text, color, hover_color, callback=None):
        self.rect = pygame.Rect(x, y, width, height)
        self.text = text
        self.color = color
        self.hover_color = hover_color
        self.callback = callback
        self.is_hovered = False
        self.disabled = False

    def draw(self, surface):
        color = self.hover_color if self.is_hovered else self.color
        if self.disabled:
            color = GRAY
        pygame.draw.rect(surface, color, self.rect)
        pygame.draw.rect(surface, BLACK, self.rect, 2)
        
        text_surf = font_small.render(self.text, True, BLACK)
        text_rect = text_surf.get_rect(center=self.rect.center)
        surface.blit(text_surf, text_rect)

    def handle_event(self, event):
        if self.disabled:
            return False
        if event.type == pygame.MOUSEMOTION:
            self.is_hovered = self.rect.collidepoint(event.pos)
        elif event.type == pygame.MOUSEBUTTONDOWN:
            if self.rect.collidepoint(event.pos) and self.callback:
                self.callback()
                return True
        return False


class Card:
    def __init__(self, value):
        self.value = value
        self.face_up = False

    def is_joker(self):
        return self.value == 'Joker'

    def is_real_card(self, round_card):
        return self.is_joker() or self.value == round_card

    def draw(self, surface, x, y, face_up=True, small=False):
        width = 60 if small else 80
        height = 90 if small else 120
        
        pygame.draw.rect(surface, WHITE, (x, y, width, height))
        pygame.draw.rect(surface, BLACK, (x, y, width, height), 2)
        
        if face_up or self.face_up:
            color = RED if self.is_joker() else BLACK
            text = font_small.render(self.value, True, color)
            text_rect = text.get_rect(center=(x + width/2, y + height/2))
            surface.blit(text, text_rect)
        else:
            pygame.draw.rect(surface, BLUE, (x + 5, y + 5, width - 10, height - 10))
            text = font_tiny.render("?", True, WHITE)
            text_rect = text.get_rect(center=(x + width/2, y + height/2))
            surface.blit(text, text_rect)


class Player:
    def __init__(self, name, position):
        self.name = name
        self.position = position
        self.hp = 2
        self.hand = []
        self.is_eliminated = False

    def draw_cards(self, deck, num):
        for _ in range(min(num, len(deck))):
            if deck:
                self.hand.append(deck.pop())

    def remove_cards(self, card_values):
        removed = []
        for value in card_values:
            for i, card in enumerate(self.hand):
                if card.value == value:
                    removed.append(self.hand.pop(i))
                    break
        return removed

    def has_cards(self):
        return len(self.hand) > 0

    def take_damage(self):
        self.hp -= 1
        if self.hp <= 0:
            self.is_eliminated = True
        return self.is_eliminated


class Deck:
    def __init__(self):
        self.cards = []
        for value in ['J', 'Q', 'K']:
            for _ in range(6):
                self.cards.append(Card(value))
        for _ in range(2):
            self.cards.append(Card('Joker'))
        self.shuffle()

    def shuffle(self):
        random.shuffle(self.cards)

    def deal(self, num):
        return [self.cards.pop() for _ in range(num) if self.cards]


class Gun:
    def __init__(self):
        self.chambers = [False] * 6
        self.current_chamber = 0
        self.reload()

    def reload(self):
        self.chambers = [False] * 6
        loaded = 0
        while loaded < 3:
            idx = random.randint(0, 5)
            if not self.chambers[idx]:
                self.chambers[idx] = True
                loaded += 1
        self.current_chamber = 0

    def fire(self):
        has_bullet = self.chambers[self.current_chamber]
        self.current_chamber += 1
        if self.current_chamber >= 6:
            self.reload()
        return has_bullet

    def bullets_remaining(self):
        return sum(1 for c in self.chambers[self.current_chamber:] if c)


class GameState:
    TITLE = "title"
    PLAYER_SELECT = "player_select"
    GAME_PLAY = "game_play"
    CHALLENGE_RESULT = "challenge_result"
    GAME_OVER = "game_over"


class LiarsBarGame:
    def __init__(self):
        self.state = GameState.TITLE
        self.num_players = 0
        self.players = []
        self.deck = None
        self.gun = None
        self.round_card = None
        self.current_player_index = 0
        self.last_player = None
        self.last_played_cards = []
        self.message = ""
        self.message_timer = 0
        self.selected_cards = []
        self.challenge_shown = False
        self.waiting_for_animation = False
        
        self._init_buttons()

    def _init_buttons(self):
        self.title_buttons = [
            Button(300, 350, 200, 60, "开始游戏", GREEN, (0, 200, 0), self._go_to_player_select),
            Button(300, 430, 200, 60, "退出游戏", RED, (200, 0, 0), self._quit_game)
        ]
        
        self.player_select_buttons = [
            Button(200, 300, 100, 80, "2人", GREEN, (0, 200, 0), lambda: self._select_players(2)),
            Button(350, 300, 100, 80, "3人", GREEN, (0, 200, 0), lambda: self._select_players(3)),
            Button(500, 300, 100, 80, "4人", GREEN, (0, 200, 0), lambda: self._select_players(4)),
            Button(350, 450, 100, 50, "返回", GRAY, DARK_GRAY, self._go_to_title)
        ]
        
        self.play_buttons = [
            Button(200, 500, 120, 50, "出牌", BLUE, (0, 150, 255), self._play_cards),
            Button(480, 500, 120, 50, "质疑", RED, (200, 0, 0), self._challenge)
        ]
        
        self.card_count_buttons = [
            Button(100, 450, 80, 40, "1张", LIGHT_GRAY, GRAY, lambda: self._set_card_count(1)),
            Button(200, 450, 80, 40, "2张", LIGHT_GRAY, GRAY, lambda: self._set_card_count(2)),
            Button(300, 450, 80, 40, "3张", LIGHT_GRAY, GRAY, lambda: self._set_card_count(3))
        ]
        
        self.game_over_buttons = [
            Button(200, 400, 150, 60, "再来一局", GREEN, (0, 200, 0), self._restart_game),
            Button(450, 400, 150, 60, "返回标题", BLUE, (0, 150, 255), self._go_to_title)
        ]
        
        self.selected_card_count = 1

    def _go_to_title(self):
        self.state = GameState.TITLE

    def _go_to_player_select(self):
        self.state = GameState.PLAYER_SELECT

    def _select_players(self, num):
        self.num_players = num
        self._init_game()

    def _quit_game(self):
        pygame.quit()
        sys.exit()

    def _init_game(self):
        self.players = []
        for i in range(self.num_players):
            self.players.append(Player(f"玩家{i+1}", i))
        
        self.deck = Deck()
        self.gun = Gun()
        
        for player in self.players:
            player.draw_cards(self.deck.cards, 5)
        
        self.round_card = random.choice(['J', 'Q', 'K'])
        self.current_player_index = random.randint(0, self.num_players - 1)
        self.last_player = None
        self.last_played_cards = []
        self.message = f"{self.players[self.current_player_index].name}的回合"
        self.message_timer = FPS * 2
        self.selected_cards = []
        self.selected_card_count = 1
        self.challenge_shown = False
        self.waiting_for_animation = False
        self.state = GameState.GAME_PLAY

    def _set_card_count(self, count):
        self.selected_card_count = count
        self.selected_cards = []

    def _get_alive_players(self):
        return [p for p in self.players if not p.is_eliminated]

    def _get_next_player(self):
        alive = self._get_alive_players()
        if len(alive) <= 1:
            return None
        
        current = self.players[self.current_player_index]
        current_idx = alive.index(current)
        next_idx = (current_idx + 1) % len(alive)
        return alive[next_idx]

    def _is_only_one_with_cards(self):
        alive = self._get_alive_players()
        players_with_cards = [p for p in alive if p.has_cards()]
        return len(players_with_cards) == 1

    def _play_cards(self):
        if self.waiting_for_animation:
            return
        
        current = self.players[self.current_player_index]
        if not current.has_cards():
            self.message = f"{current.name}没有牌了，无法出牌"
            self.message_timer = FPS * 2
            return
        
        if len(self.selected_cards) != self.selected_card_count:
            self.message = f"请选择{self.selected_card_count}张牌"
            self.message_timer = FPS * 2
            return
        
        self.last_player = current
        self.last_played_cards = self.selected_cards.copy()
        
        for card_value in self.selected_cards:
            for i, card in enumerate(current.hand):
                if card.value == card_value:
                    current.hand.pop(i)
                    break
        
        self.message = f"{current.name}出了{len(self.selected_cards)}张牌"
        self.message_timer = FPS * 2
        self.selected_cards = []
        
        self._next_turn()

    def _challenge(self):
        if self.waiting_for_animation:
            return
        
        if self.last_player is None:
            self.message = "还没有人出过牌，无法质疑"
            self.message_timer = FPS * 2
            return
        
        current = self.players[self.current_player_index]
        
        has_fake = False
        for card_value in self.last_played_cards:
            card = Card(card_value)
            if not card.is_real_card(self.round_card):
                has_fake = True
                break
        
        if has_fake:
            self.message = f"质疑成功！{self.last_player.name}出了假牌！"
            self.message_timer = FPS * 3
            target = self.last_player
        else:
            self.message = f"质疑失败！{self.last_player.name}出的都是真牌！"
            self.message_timer = FPS * 3
            target = current
        
        self.challenge_target = target
        self.challenge_shown = True
        self.waiting_for_animation = True
        self.state = GameState.CHALLENGE_RESULT

    def _execute_gunshot(self):
        target = self.challenge_target
        
        has_bullet = self.gun.fire()
        
        if has_bullet:
            eliminated = target.take_damage()
            self.message = f"砰！{target.name}中弹了！HP: {target.hp}"
            if eliminated:
                self.message += f" {target.name}被淘汰了！"
        else:
            self.message = f"咔哒！{target.name}幸运躲过！"
        
        self.message_timer = FPS * 3
        
        alive = self._get_alive_players()
        if len(alive) <= 1:
            self.winner = alive[0] if alive else None
            self.state = GameState.GAME_OVER
            return
        
        self.last_player = None
        self.last_played_cards = []
        self.round_card = random.choice(['J', 'Q', 'K'])
        
        if not self._is_only_one_with_cards():
            self._next_turn()
        
        self.waiting_for_animation = False
        self.state = GameState.GAME_PLAY

    def _next_turn(self):
        alive = self._get_alive_players()
        current = self.players[self.current_player_index]
        current_idx = alive.index(current)
        next_idx = (current_idx + 1) % len(alive)
        next_player = alive[next_idx]
        
        self.current_player_index = self.players.index(next_player)
        
        if self._is_only_one_with_cards():
            if not next_player.has_cards():
                self.message = f"只有一个玩家有牌了，{next_player.name}必须质疑"
                self.message_timer = FPS * 2
                self.waiting_for_animation = True
            else:
                self.message = f"{next_player.name}必须质疑，因为其他人都没牌了"
                self.message_timer = FPS * 2
        else:
            self.message = f"{next_player.name}的回合"
            self.message_timer = FPS * 2

    def _restart_game(self):
        self._init_game()

    def _handle_card_click(self, player, mouse_pos):
        if player != self.players[self.current_player_index]:
            return
        
        start_x = 150
        spacing = 90
        
        for i, card in enumerate(player.hand):
            card_x = start_x + i * spacing
            card_rect = pygame.Rect(card_x, 300, 80, 120)
            
            if card_rect.collidepoint(mouse_pos):
                if card.value in self.selected_cards:
                    self.selected_cards.remove(card.value)
                else:
                    if len(self.selected_cards) < self.selected_card_count:
                        self.selected_cards.append(card.value)
                break

    def handle_event(self, event):
        if event.type == pygame.QUIT:
            self._quit_game()
        
        if self.state == GameState.TITLE:
            for btn in self.title_buttons:
                btn.handle_event(event)
        
        elif self.state == GameState.PLAYER_SELECT:
            for btn in self.player_select_buttons:
                btn.handle_event(event)
        
        elif self.state == GameState.GAME_PLAY:
            if event.type == pygame.MOUSEBUTTONDOWN:
                self._handle_card_click(self.players[self.current_player_index], event.pos)
            
            if self.waiting_for_animation:
                if event.type == pygame.MOUSEBUTTONDOWN or event.type == pygame.KEYDOWN:
                    self.waiting_for_animation = False
            else:
                for btn in self.card_count_buttons:
                    btn.handle_event(event)
                
                can_play = self.last_player is None or not self._is_only_one_with_cards()
                can_challenge = self.last_player is not None
                
                self.play_buttons[0].disabled = not can_play
                self.play_buttons[1].disabled = not can_challenge
                
                for btn in self.play_buttons:
                    btn.handle_event(event)
        
        elif self.state == GameState.CHALLENGE_RESULT:
            if event.type == pygame.MOUSEBUTTONDOWN or event.type == pygame.KEYDOWN:
                if self.challenge_shown:
                    self._execute_gunshot()
        
        elif self.state == GameState.GAME_OVER:
            for btn in self.game_over_buttons:
                btn.handle_event(event)

    def update(self):
        if self.message_timer > 0:
            self.message_timer -= 1
        
        alive = self._get_alive_players()
        if len(alive) == 1 and self.state == GameState.GAME_PLAY:
            self.winner = alive[0]
            self.state = GameState.GAME_OVER

    def draw(self):
        screen.fill(GREEN)
        
        if self.state == GameState.TITLE:
            self._draw_title()
        
        elif self.state == GameState.PLAYER_SELECT:
            self._draw_player_select()
        
        elif self.state == GameState.GAME_PLAY:
            self._draw_game_play()
        
        elif self.state == GameState.CHALLENGE_RESULT:
            self._draw_challenge_result()
        
        elif self.state == GameState.GAME_OVER:
            self._draw_game_over()

    def _draw_title(self):
        title = font_large.render("骗子酒吧", True, GOLD)
        title_rect = title.get_rect(center=(SCREEN_WIDTH//2, 150))
        screen.blit(title, title_rect)
        
        subtitle = font_medium.render("Liar's Bar", True, WHITE)
        subtitle_rect = subtitle.get_rect(center=(SCREEN_WIDTH//2, 230))
        screen.blit(subtitle, subtitle_rect)
        
        for btn in self.title_buttons:
            btn.draw(screen)

    def _draw_player_select(self):
        text = font_medium.render("选择玩家数量", True, WHITE)
        text_rect = text.get_rect(center=(SCREEN_WIDTH//2, 150))
        screen.blit(text, text_rect)
        
        for btn in self.player_select_buttons:
            btn.draw(screen)

    def _draw_game_play(self):
        round_text = font_medium.render(f"本回合真牌: {self.round_card}", True, GOLD)
        round_rect = round_text.get_rect(center=(SCREEN_WIDTH//2, 80))
        screen.blit(round_text, round_rect)
        
        gun_text = font_small.render(f"手枪剩余子弹: {self.gun.bullets_remaining()}/6", True, RED)
        screen.blit(gun_text, (550, 20))
        
        self._draw_opponents()
        
        current = self.players[self.current_player_index]
        self._draw_current_player_hand(current)
        
        if self.last_player:
            last_text = font_small.render(f"{self.last_player.name}出了{len(self.last_played_cards)}张牌", True, WHITE)
            screen.blit(last_text, (300, 180))
        
        if self.message_timer > 0 and self.message:
            msg_surf = font_small.render(self.message, True, WHITE)
            msg_rect = msg_surf.get_rect(center=(SCREEN_WIDTH//2, 250))
            pygame.draw.rect(screen, DARK_GRAY, (msg_rect.x - 10, msg_rect.y - 5, msg_rect.width + 20, msg_rect.height + 10))
            screen.blit(msg_surf, msg_rect)
        
        if not self.waiting_for_animation:
            for btn in self.card_count_buttons:
                btn.draw(screen)
            
            count_text = font_tiny.render(f"已选择: {len(self.selected_cards)}/{self.selected_card_count}", True, WHITE)
            screen.blit(count_text, (450, 460))
            
            for btn in self.play_buttons:
                btn.draw(screen)

    def _draw_opponents(self):
        alive = self._get_alive_players()
        current = self.players[self.current_player_index]
        
        positions = [
            (100, 100),
            (700, 100),
            (700, 300)
        ]
        
        pos_idx = 0
        for player in self.players:
            if player != current and not player.is_eliminated:
                x, y = positions[pos_idx]
                pos_idx += 1
                
                name_text = font_small.render(player.name, True, WHITE)
                screen.blit(name_text, (x - 40, y - 30))
                
                hp_text = font_tiny.render(f"HP: {player.hp}", True, RED)
                screen.blit(hp_text, (x - 40, y - 5))
                
                card_count = len(player.hand)
                for i in range(min(card_count, 5)):
                    Card('?').draw(screen, x + i * 20, y, face_up=False, small=True)
                
                if player == current:
                    pygame.draw.rect(screen, GOLD, (x - 50, y - 35, 200, 140), 3)

    def _draw_current_player_hand(self, player):
        name_text = font_medium.render(player.name, True, GOLD)
        screen.blit(name_text, (150, 270))
        
        hp_text = font_small.render(f"HP: {player.hp}", True, RED)
        screen.blit(hp_text, (150, 300))
        
        start_x = 150
        spacing = 90
        
        for i, card in enumerate(player.hand):
            x = start_x + i * spacing
            is_selected = card.value in self.selected_cards
            y_offset = -20 if is_selected else 0
            
            card.draw(screen, x, 300 + y_offset)
            
            if is_selected:
                pygame.draw.rect(screen, GOLD, (x - 2, 300 + y_offset - 2, 84, 124), 3)

    def _draw_challenge_result(self):
        self._draw_game_play()
        
        overlay = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT))
        overlay.set_alpha(128)
        overlay.fill(BLACK)
        screen.blit(overlay, (0, 0))
        
        if self.challenge_shown:
            msg_text = font_medium.render(self.message, True, WHITE)
            msg_rect = msg_text.get_rect(center=(SCREEN_WIDTH//2, 200))
            screen.blit(msg_text, msg_rect)
            
            gun_text = font_medium.render(f"{self.challenge_target.name} 拿起了手枪...", True, RED)
            gun_rect = gun_text.get_rect(center=(SCREEN_WIDTH//2, 300))
            screen.blit(gun_text, gun_rect)
            
            prompt = font_tiny.render("点击或按任意键继续...", True, LIGHT_GRAY)
            prompt_rect = prompt.get_rect(center=(SCREEN_WIDTH//2, 400))
            screen.blit(prompt, prompt_rect)

    def _draw_game_over(self):
        screen.fill(DARK_GRAY)
        
        if self.winner:
            win_text = font_large.render(f"{self.winner.name} 获胜！", True, GOLD)
        else:
            win_text = font_large.render("游戏结束！", True, GOLD)
        
        win_rect = win_text.get_rect(center=(SCREEN_WIDTH//2, 200))
        screen.blit(win_text, win_rect)
        
        for btn in self.game_over_buttons:
            btn.draw(screen)


def main():
    game = LiarsBarGame()
    
    while True:
        for event in pygame.event.get():
            game.handle_event(event)
        
        game.update()
        game.draw()
        
        pygame.display.flip()
        clock.tick(FPS)


if __name__ == "__main__":
    main()
