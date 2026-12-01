import math
import os
import random
import sys
import time

import pygame as pg


WIDTH, HEIGHT = 1100, 650

# 押下キーと移動量の対応関係
DELTA = {
    pg.K_UP: (0, -5),
    pg.K_DOWN: (0, 5),
    pg.K_LEFT: (-5, 0),
    pg.K_RIGHT: (5, 0),
}

os.chdir(os.path.dirname(os.path.abspath(__file__)))


def check_bound(obj_rct: pg.Rect) -> tuple[bool, bool]:
    """Rectが画面内にあるか横方向と縦方向について判定する。"""
    horizontal = 0 <= obj_rct.left and obj_rct.right <= WIDTH
    vertical = 0 <= obj_rct.top and obj_rct.bottom <= HEIGHT
    return horizontal, vertical


def gameover(screen: pg.Surface) -> None:
    """
    ゲームオーバー画面を5秒間表示する。
    引数：ゲーム画面のSurface
    戻り値：なし
    """
    overlay = pg.Surface((WIDTH, HEIGHT))
    overlay.fill((0, 0, 0))
    overlay.set_alpha(200)

    font = pg.font.Font(None, 80)
    text_img = font.render("Game Over", True, (255, 255, 255))
    text_rct = text_img.get_rect(center=(WIDTH // 2, HEIGHT // 2))
    overlay.blit(text_img, text_rct)

    # 泣いているこうかとんを文字の左右に配置する
    cry_img = pg.image.load("fig/8.png")
    left_rct = cry_img.get_rect(
        midright=(text_rct.left - 20, HEIGHT // 2)
    )
    right_rct = cry_img.get_rect(
        midleft=(text_rct.right + 20, HEIGHT // 2)
    )
    overlay.blit(cry_img, left_rct)
    overlay.blit(cry_img, right_rct)

    screen.blit(overlay, (0, 0))
    pg.display.update()
    time.sleep(5)


def init_bb_imgs() -> tuple[list[pg.Surface], list[int]]:
    """
    10段階の爆弾画像と速度倍率を生成する。
    引数：なし
    戻り値：爆弾Surfaceのリストと速度倍率のリスト
    """
    bb_imgs = []
    bb_accs = []

    for r in range(1, 11):
        bb_img = pg.Surface((20 * r, 20 * r))
        pg.draw.circle(
            bb_img, (255, 0, 0), (10 * r, 10 * r), 10 * r
        )
        bb_img.set_colorkey((0, 0, 0))
        bb_imgs.append(bb_img)
        bb_accs.append(r)

    return bb_imgs, bb_accs


def get_kk_imgs() -> dict[tuple[int, int], pg.Surface]:
    """
    移動方向に対応するこうかとん画像を生成する。
    引数：なし
    戻り値：移動量タプルと画像Surfaceの辞書
    """
    base_img = pg.image.load("fig/3.png")
    right_img = pg.transform.flip(base_img, True, False)

    kk_imgs = {
        (0, 0): pg.transform.rotozoom(base_img, 0, 0.9),
        (-5, 0): pg.transform.rotozoom(base_img, 0, 0.9),
        (-5, -5): pg.transform.rotozoom(base_img, -45, 0.9),
        (0, -5): pg.transform.rotozoom(right_img, 90, 0.9),
        (5, -5): pg.transform.rotozoom(right_img, 45, 0.9),
        (5, 0): pg.transform.rotozoom(right_img, 0, 0.9),
        (5, 5): pg.transform.rotozoom(right_img, -45, 0.9),
        (0, 5): pg.transform.rotozoom(right_img, -90, 0.9),
        (-5, 5): pg.transform.rotozoom(base_img, 45, 0.9),
    }

    return kk_imgs


def calc_orientation(
    org: pg.Rect,
    dst: pg.Rect,
    current_xy: tuple[float, float],
) -> tuple[float, float]:
    """
    爆弾からこうかとんへの移動方向を計算する。
    引数：爆弾Rect、こうかとんRect、現在の速度ベクトル
    戻り値：正規化した速度ベクトル、または現在の速度ベクトル
    """
    dx = dst.centerx - org.centerx
    dy = dst.centery - org.centery
    distance = math.hypot(dx, dy)

    # 距離が300未満の場合は慣性を維持する
    if distance < 300:
        return current_xy

    speed = math.sqrt(50)
    return dx / distance * speed, dy / distance * speed


def main():
    pg.display.set_caption("逃げろ！こうかとん")
    screen = pg.display.set_mode((WIDTH, HEIGHT))
    bg_img = pg.image.load("fig/pg_bg.jpg")
    kk_imgs = get_kk_imgs()
    kk_img = kk_imgs[(0, 0)]
    kk_rct = kk_img.get_rect()
    kk_rct.center = 300, 200

    # 10段階の爆弾画像と速度倍率を準備する
    bb_imgs, bb_accs = init_bb_imgs()
    bb_img = bb_imgs[0]

    # 爆弾の初期位置と速度
    bb_rct = bb_img.get_rect()
    bb_rct.center = (
        random.randint(10, WIDTH - 10),
        random.randint(10, HEIGHT - 10),
    )
    vx, vy = 5, 5

    clock = pg.time.Clock()
    tmr = 0

    while True:
        for event in pg.event.get():
            if event.type == pg.QUIT:
                return

        screen.blit(bg_img, [0, 0])

        key_lst = pg.key.get_pressed()
        sum_mv = [0, 0]

        # 押下されたキーの移動量を合計する
        for key, delta in DELTA.items():
            if key_lst[key]:
                sum_mv[0] += delta[0]
                sum_mv[1] += delta[1]

        # 画面外に出た場合は移動前の位置に戻す
        kk_rct.move_ip(sum_mv)
        if not all(check_bound(kk_rct)):
            kk_rct.move_ip(-sum_mv[0], -sum_mv[1])

        # 移動方向に応じて画像を切り替える
        kk_img = kk_imgs[tuple(sum_mv)]
        kk_rct = kk_img.get_rect(center=kk_rct.center)
        kk_rct.clamp_ip(screen.get_rect())
        screen.blit(kk_img, kk_rct)

        # 爆弾の移動と画面端での反射
        # 経過時間に応じて爆弾の大きさと速度を変更する
        level = min(tmr // 500, 9)
        bb_img = bb_imgs[level]
        bb_rct = bb_img.get_rect(center=bb_rct.center)

        # こうかとんの位置に応じて爆弾の移動方向を更新する
        vx, vy = calc_orientation(bb_rct, kk_rct, (vx, vy))

        avx = vx * bb_accs[level]
        avy = vy * bb_accs[level]
        bb_rct.move_ip(avx, avy)
        horizontal, vertical = check_bound(bb_rct)

        if not horizontal:
            vx = -vx

        if not vertical:
            vy = -vy

        bb_rct.clamp_ip(screen.get_rect())
        screen.blit(bb_img, bb_rct)

        # こうかとんと爆弾の衝突判定
        if kk_rct.colliderect(bb_rct):
            gameover(screen)
            return

        pg.display.update()
        tmr += 1
        clock.tick(50)


if __name__ == "__main__":
    pg.init()
    main()
    pg.quit()
    sys.exit()
