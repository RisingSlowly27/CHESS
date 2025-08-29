import pygame

# === Setup ===
pygame.init()
WIDTH, HEIGHT = 640, 700   # Extra space for status bar
ROWS, COLS = 8, 8
SQ_SIZE = WIDTH // COLS

# Colors
WHITE = (232, 235, 239)
BLACK = (125, 135, 150)
HIGHLIGHT = (186, 202, 68)
MOVE_DOT = (50, 200, 50)
PROMO_BG = (50, 50, 50)
STATUS_BG = (30, 30, 30)
STATUS_TEXT = (240, 240, 240)

screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Chess")
font = pygame.font.SysFont("Arial", 28)

# Load images
pieces = {}
for piece in ["wp","wr","wn","wb","wq","wk","bp","br","bn","bb","bq","bk"]:
    img = pygame.image.load(f"CHESS/assets/{piece}.png")
    pieces[piece] = pygame.transform.scale(img, (SQ_SIZE, SQ_SIZE))

# Initial board
board = [
    ["br","bn","bb","bq","bk","bb","bn","br"],
    ["bp","bp","bp","bp","bp","bp","bp","bp"],
    ["","","","","","","",""],
    ["","","","","","","",""],
    ["","","","","","","",""],
    ["","","","","","","",""],
    ["wp","wp","wp","wp","wp","wp","wp","wp"],
    ["wr","wn","wb","wq","wk","wb","wn","wr"]
]

selected = None
turn = "w"
possible_moves = []
moved_pieces = set()  # track moved rooks/kings for castling
en_passant = None     # square available for en passant
promotion_choice = None
promotion_square = None
game_over = False
status_message = "White to move"

# === Helpers ===
def draw_board():
    for row in range(ROWS):
        for col in range(COLS):
            color = WHITE if (row+col) % 2 == 0 else BLACK
            pygame.draw.rect(screen, color, (col*SQ_SIZE, row*SQ_SIZE, SQ_SIZE, SQ_SIZE))
            if selected == (row, col):
                pygame.draw.rect(screen, HIGHLIGHT, (col*SQ_SIZE, row*SQ_SIZE, SQ_SIZE, SQ_SIZE))
            piece = board[row][col]
            if piece != "":
                screen.blit(pieces[piece], (col*SQ_SIZE, row*SQ_SIZE))
    for (r, c) in possible_moves:
        center = (c*SQ_SIZE + SQ_SIZE//2, r*SQ_SIZE + SQ_SIZE//2)
        pygame.draw.circle(screen, MOVE_DOT, center, 10)

def draw_status():
    pygame.draw.rect(screen, STATUS_BG, (0, WIDTH, WIDTH, HEIGHT-WIDTH))
    text = font.render(status_message, True, STATUS_TEXT)
    screen.blit(text, (20, WIDTH + 15))

def get_square(pos):
    x, y = pos
    if y >= WIDTH:   # Clicked on status bar
        return None
    return y // SQ_SIZE, x // SQ_SIZE

def in_bounds(r,c):
    return 0 <= r < 8 and 0 <= c < 8

def king_pos(color):
    for r in range(8):
        for c in range(8):
            if board[r][c] == color+"k":
                return (r,c)
    return None

# === Legal Move Generation ===
def valid_moves(piece, start, check_check=True):
    sr, sc = start
    moves = []
    color = piece[0]
    kind = piece[1]

    # Pawn
    if kind == "p":
        direction = -1 if color == "w" else 1
        if in_bounds(sr+direction, sc) and board[sr+direction][sc] == "":
            moves.append((sr+direction, sc))
            if (color=="w" and sr==6) or (color=="b" and sr==1):
                if board[sr+2*direction][sc] == "":
                    moves.append((sr+2*direction, sc))
        for dc in [-1,1]:
            nr,nc = sr+direction, sc+dc
            if in_bounds(nr,nc):
                if board[nr][nc] != "" and board[nr][nc][0]!=color:
                    moves.append((nr,nc))
                if en_passant == (nr,nc):
                    moves.append((nr,nc))

    # Rook
    elif kind=="r":
        for dr,dc in [(1,0),(-1,0),(0,1),(0,-1)]:
            r,c=sr+dr,sc+dc
            while in_bounds(r,c):
                if board[r][c]=="":
                    moves.append((r,c))
                else:
                    if board[r][c][0]!=color:
                        moves.append((r,c))
                    break
                r+=dr; c+=dc

    # Bishop
    elif kind=="b":
        for dr,dc in [(1,1),(1,-1),(-1,1),(-1,-1)]:
            r,c=sr+dr,sc+dc
            while in_bounds(r,c):
                if board[r][c]=="":
                    moves.append((r,c))
                else:
                    if board[r][c][0]!=color:
                        moves.append((r,c))
                    break
                r+=dr; c+=dc

    # Queen
    elif kind=="q":
        moves.extend(valid_moves(color+"r",(sr,sc),False))
        moves.extend(valid_moves(color+"b",(sr,sc),False))

    # Knight
    elif kind=="n":
        for dr,dc in [(2,1),(2,-1),(-2,1),(-2,-1),(1,2),(1,-2),(-1,2),(-1,-2)]:
            r,c=sr+dr,sc+dc
            if in_bounds(r,c) and (board[r][c]=="" or board[r][c][0]!=color):
                moves.append((r,c))

    # King
    elif kind=="k":
        for dr in [-1,0,1]:
            for dc in [-1,0,1]:
                if dr==0 and dc==0: continue
                r,c=sr+dr,sc+dc
                if in_bounds(r,c) and (board[r][c]=="" or board[r][c][0]!=color):
                    moves.append((r,c))
        # Castling
        if (color+"k") not in moved_pieces:
            # kingside
            if (color+"r0") not in moved_pieces:
                if all(board[sr][col]=="" for col in [sc+1,sc+2]):
                    moves.append((sr,sc+2))
            # queenside
            if (color+"r1") not in moved_pieces:
                if all(board[sr][col]=="" for col in [sc-1,sc-2,sc-3]):
                    moves.append((sr,sc-2))

    # If checking legality
    if check_check:
        legal=[]
        for (r,c) in moves:
            save=board[r][c]
            board[r][c]=piece; board[sr][sc]=""
            if not is_in_check(color):
                legal.append((r,c))
            board[sr][sc]=piece; board[r][c]=save
        return legal
    return moves

def is_in_check(color):
    kr,kc = king_pos(color)
    for r in range(8):
        for c in range(8):
            if board[r][c]!="" and board[r][c][0]!=color:
                if (kr,kc) in valid_moves(board[r][c],(r,c),False):
                    return True
    return False

def has_moves(color):
    for r in range(8):
        for c in range(8):
            if board[r][c]!="" and board[r][c][0]==color:
                if valid_moves(board[r][c],(r,c)):
                    return True
    return False

# === Pawn Promotion Menu ===
def draw_promotion_menu(color):
    pygame.draw.rect(screen, PROMO_BG, (WIDTH//4, HEIGHT//4, WIDTH//2, HEIGHT//2))
    choices = ["q","r","b","n"]
    for i,ch in enumerate(choices):
        piece = color+ch
        x = WIDTH//4 + i*SQ_SIZE*2//1.5
        y = HEIGHT//2 - SQ_SIZE//2
        rect = pygame.Rect(x,y,SQ_SIZE,SQ_SIZE)
        pygame.draw.rect(screen,(200,200,200),rect)
        screen.blit(pieces[piece], (x,y))
    pygame.display.flip()
    return choices

def handle_promotion_click(pos,color):
    choices=["q","r","b","n"]
    for i,ch in enumerate(choices):
        x = WIDTH//4 + i*SQ_SIZE*2//1.5
        y = HEIGHT//2 - SQ_SIZE//2
        rect = pygame.Rect(x,y,SQ_SIZE,SQ_SIZE)
        if rect.collidepoint(pos):
            return color+ch
    return None

# === Main Loop ===
running=True
while running:
    draw_board()
    draw_status()

    # Promotion menu
    if promotion_choice:
        draw_promotion_menu(promotion_choice)

    pygame.display.flip()
    for event in pygame.event.get():
        if event.type==pygame.QUIT:
            running=False

        if event.type==pygame.MOUSEBUTTONDOWN:
            if promotion_choice:
                choice=handle_promotion_click(pygame.mouse.get_pos(),promotion_choice)
                if choice:
                    r,c=promotion_square
                    board[r][c]=choice
                    promotion_choice=None
                    promotion_square=None
                    turn="b" if turn=="w" else "w"
                    status_message = "White to move" if turn=="w" else "Black to move"
            elif not game_over:
                sq=get_square(pygame.mouse.get_pos())
                if sq is None: continue
                row,col=sq
                if selected is None:
                    if board[row][col]!="" and board[row][col][0]==turn:
                        selected=(row,col)
                        possible_moves=valid_moves(board[row][col],selected)
                else:
                    sr,sc=selected
                    piece=board[sr][sc]
                    if (row,col) in possible_moves:
                        # Castling
                        if piece[1]=="k" and abs(col-sc)==2:
                            if col>sc:  # kingside
                                board[sr][5]=board[sr][7]; board[sr][7]=""
                            else:       # queenside
                                board[sr][3]=board[sr][0]; board[sr][0]=""
                        # En passant
                        if piece[1]=="p" and (row,col)==en_passant:
                            board[sr][col]=""
                        # Move
                        board[row][col]=piece
                        board[sr][sc]=""

                        # Track moved
                        if piece[1]=="k":
                            moved_pieces.add(piece)
                        if piece[1]=="r":
                            if sc==0: moved_pieces.add(piece+"1")
                            if sc==7: moved_pieces.add(piece+"0")

                        # Promotion
                        if piece[1]=="p" and (row==0 or row==7):
                            promotion_choice=turn
                            promotion_square=(row,col)
                        else:
                            turn="b" if turn=="w" else "w"

                            # Update status
                            if is_in_check(turn):
                                if not has_moves(turn):
                                    status_message=f"Checkmate! {'White' if turn=='b' else 'Black'} wins"
                                    game_over=True
                                else:
                                    status_message=f"{'White' if turn=='w' else 'Black'} to move - Check!"
                            else:
                                if not has_moves(turn):
                                    status_message="Stalemate!"
                                    game_over=True
                                else:
                                    status_message="White to move" if turn=="w" else "Black to move"

                        # En passant flag
                        if piece[1]=="p" and abs(row-sr)==2:
                            en_passant=((row+sr)//2,col)
                        else:
                            en_passant=None
                    selected=None
                    possible_moves=[]
pygame.quit()
