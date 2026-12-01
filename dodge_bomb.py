import math
import os
import random
import sys
import time

import pygame as pg


# ゲーム画面の横幅と高さをピクセル単位で設定する
WIDTH, HEIGHT = 1100, 650

# 押下キーと移動量の対応関係
DELTA = {
    pg.K_UP: (0, -5),
    pg.K_DOWN: (0, 5),
    pg.K_LEFT: (-5, 0),
    pg.K_RIGHT: (5, 0),
}

# 画像ファイルを読み込めるように作業ディレクトリを変更する
os.chdir(os.path.dirname(os.path.abspath(__file__)))


def check_bound(obj_rct: pg.Rect) -> tuple[bool, bool]:
    """Rectが画面内にあるか横方向と縦方向について判定する。"""
    # オブジェクトの左右の端が画面内にあるか判定する
    horizontal = 0 <= obj_rct.left and obj_rct.right <= WIDTH
    # オブジェクトの上下の端が画面内にあるか判定する
    vertical = 0 <= obj_rct.top and obj_rct.bottom <= HEIGHT
    return horizontal, vertical


def gameover(screen: pg.Surface) -> None:
    """
    ゲームオーバー画面を5秒間表示する。
    引数：ゲーム画面のSurface
    戻り値：なし
    """
    # ゲーム画面と同じ大きさの暗転用Surfaceを生成する
    overlay = pg.Surface((WIDTH, HEIGHT))
    overlay.fill((0, 0, 0))
    # 背景が薄く見えるように透明度を設定する
    overlay.set_alpha(200)

    # ゲームオーバーの文字を表示するためのフォントを設定する
    font = pg.font.Font(None, 80)
    text_img = font.render("Game Over", True, (255, 255, 255))
    # ゲームオーバーの文字を画面中央に配置する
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
    # ゲームオーバー画面を5秒間表示する
    time.sleep(5)


def init_bb_imgs() -> tuple[list[pg.Surface], list[int]]:
    """
    10段階の爆弾画像と速度倍率を生成する。
    引数：なし
    戻り値：爆弾Surfaceのリストと速度倍率のリスト
    """
    # 各段階の爆弾画像を格納するリスト
    bb_imgs = []
    # 各段階の速度倍率を格納するリスト
    bb_accs = []

    # 爆弾の大きさと速度倍率を10段階分生成する
    for r in range(1, 11):
        bb_img = pg.Surface((20 * r, 20 * r))
        pg.draw.circle(
            bb_img, (255, 0, 0), (10 * r, 10 * r), 10 * r
        )
        # 爆弾画像の黒い背景を透明にする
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
    # 左向きのこうかとんの元画像を読み込む
    base_img = pg.image.load("fig/3.png")
    # 元画像を左右反転させて右向きの画像を生成する
    right_img = pg.transform.flip(base_img, True, False)

    # 停止状態と8方向の移動に対応する画像を辞書に格納する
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
    # 爆弾とこうかとんの中心座標の差を求める
    dx = dst.centerx - org.centerx
    dy = dst.centery - org.centery
    # 2点間のユークリッド距離を計算する
    distance = math.hypot(dx, dy)

    # 距離が300未満の場合は慣性を維持する
    if distance < 300:
        return current_xy

    # 初期速度ベクトルと同じ大きさに正規化する
    speed = math.sqrt(50)
    return dx / distance * speed, dy / distance * speed


def main():
    # ゲームウィンドウのタイトルを設定する
    pg.display.set_caption("逃げろ！こうかとん")
    # 指定した画面サイズでウィンドウを生成する
    screen = pg.display.set_mode((WIDTH, HEIGHT))
    # ゲームの背景画像を読み込む
    bg_img = pg.image.load("fig/pg_bg.jpg")
    kk_imgs = get_kk_imgs()
    kk_img = kk_imgs[(0, 0)]
    kk_rct = kk_img.get_rect()
    # こうかとんの初期位置を設定する
    kk_rct.center = 300, 200

    # 10段階の爆弾画像と速度倍率を準備する
    bb_imgs, bb_accs = init_bb_imgs()
    bb_img = bb_imgs[0]

    # 爆弾の初期位置と速度
    bb_rct = bb_img.get_rect()
    # 爆弾の初期位置を画面内からランダムに決定する
    bb_rct.center = (
        random.randint(10, WIDTH - 10),
        random.randint(10, HEIGHT - 10),
    )
    # 爆弾の横方向と縦方向の初期速度を設定する
    vx, vy = 5, 5

    # ゲームのフレームレートを管理する
    clock = pg.time.Clock()
    # 経過フレーム数を記録する変数を初期化する
    tmr = 0

    # ゲームが終了するまで描画と移動処理を繰り返す
    while True:
        # ウィンドウの終了操作などのイベントを取得する
        for event in pg.event.get():
            if event.type == pg.QUIT:
                return

        # 背景を再描画して前のフレームの画像を消す
        screen.blit(bg_img, [0, 0])

        # 現在押されているキーの状態を取得する
        key_lst = pg.key.get_pressed()
        # こうかとんの横方向と縦方向の移動量を初期化する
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
        # 画像の回転後もこうかとんが画面内に収まるようにする
        kk_rct.clamp_ip(screen.get_rect())
        screen.blit(kk_img, kk_rct)

        # 爆弾の移動と画面端での反射
        # 経過時間に応じて爆弾の大きさと速度を変更する
        # 500フレームごとに爆弾の強化段階を上げる
        level = min(tmr // 500, 9)
        bb_img = bb_imgs[level]
        # 爆弾の中心位置を維持したまま当たり判定の大きさを変更する
        bb_rct = bb_img.get_rect(center=bb_rct.center)

        # こうかとんの位置に応じて爆弾の移動方向を更新する
        vx, vy = calc_orientation(bb_rct, kk_rct, (vx, vy))

        # 現在の速度に強化段階の倍率を掛ける
        avx = vx * bb_accs[level]
        avy = vy * bb_accs[level]
        # 計算した速度に従って爆弾を移動させる
        bb_rct.move_ip(avx, avy)
        horizontal, vertical = check_bound(bb_rct)

        # 左右の壁に到達した場合は横方向の速度を反転する
        if not horizontal:
            vx = -vx
        # 上下の壁に到達した場合は縦方向の速度を反転する
        if not vertical:
            vy = -vy

        # 爆弾が画面外に残らないように位置を補正する
        bb_rct.clamp_ip(screen.get_rect())
        screen.blit(bb_img, bb_rct)

        # こうかとんと爆弾の衝突判定
        if kk_rct.colliderect(bb_rct):
            gameover(screen)
            return

        # 描画した内容をゲーム画面に反映する
        pg.display.update()
        # 経過フレーム数を1増やす
        tmr += 1
        # ゲームの動作速度を最大50FPSに制限する
        clock.tick(50)


# このファイルを直接実行した場合のみゲームを開始する
if __name__ == "__main__":
    pg.init()
    main()
    pg.quit()
    sys.exit()
