from math import sqrt, tan, pi
from copy import deepcopy
from typing import Tuple, Final
from glob import glob

import cv2
import numpy as np
from PIL import Image

from metrics.types import AnalyzeType, PointTyping
from metrics.video import Video


class Plantoscopy:
    maxval: int = 255
    best_L: Final[Tuple[int, int, float]] = (26, 4, 0.016046139380579895)
    best_R: Final[Tuple[int, int, float]] = (70, 4, 0.012034950826259182)
    # best_R = (103, 3, 0.04073759613486704)
    best_Video: Final[Tuple[int, int, float]] = (10, 3, 0.012034950826259182)

    def __init__(self, path: str, type: AnalyzeType = AnalyzeType.PHOTO, right_side: bool = True) -> None:
        self._type = type
        self._path = path
        self.best = self.best_R if right_side else self.best_L
        self.best = self.best if self._type == AnalyzeType.PHOTO else self.best_Video
        self.thresh = 127 if self._type == AnalyzeType.PHOTO else 15
        self.thresh_type = cv2.THRESH_BINARY if self._type == AnalyzeType.PHOTO else cv2.THRESH_BINARY_INV

        # reading image
        if type == AnalyzeType.PHOTO:
            self.img = cv2.imread(self._path)
            # if self.img is None:
            #     raise FileNotFoundError()

        if type == AnalyzeType.VIDEO:
            self.vid = Video(self._path)

    def _draw_contour(
            self,
            size: int,
            sides: int,
            arcLength: float = 0.01,
            img_copy=None,
    ) -> dict[str, np.ndarray | int | None] | None:
        # image parameters
        if img_copy is None:
            img_copy = deepcopy(self.img)
        height, width, _ = img_copy.shape

        lab = cv2.cvtColor(img_copy, cv2.COLOR_BGR2LAB)
        l_channel, a, b = cv2.split(lab)
        clahe = cv2.createCLAHE(clipLimit=1.2, tileGridSize=(1, 1))
        cl = clahe.apply(l_channel)
        limg = cv2.merge((cl, a, b))
        contrast = cv2.cvtColor(limg, cv2.COLOR_LAB2BGR)
        # cv2.imwrite('./contrast.jpg', contrast)

        # converting image into grayscale image
        gray = cv2.cvtColor(contrast, cv2.COLOR_BGR2GRAY)
        # cv2.imwrite('./gray.jpg', gray)


        # setting threshold of gray image
        _, threshold = cv2.threshold(gray, self.thresh, self.maxval, self.thresh_type)
        # cv2.imwrite('./threshold.jpg', threshold)

        # raise Exception()

        # using a findContours() function
        contours, _ = cv2.findContours(
            threshold, cv2.RETR_TREE, cv2.CHAIN_APPROX_SIMPLE)

        contours = list(filter(
            lambda e: e.size > size
            and len(cv2.approxPolyDP(e, abs(arcLength) * cv2.arcLength(e, True), True)) > sides,
            contours)
        )

        contours = np.vstack(contours) if contours else None

        return {'contours': contours, 'height': height, 'width': width} if contours is not None else None

    @staticmethod
    def _calc_line_length(line: PointTyping.LINE) -> float:
        return sqrt((line[1][0] - line[0][0])**2 + (line[1][1] - line[0][1])**2)

    @staticmethod
    def _midpoint(
            ptA: PointTyping.POINT,
            ptB: PointTyping.POINT,
    ) -> PointTyping.POINT:
        return round((ptA[0] + ptB[0]) * 0.5), round((ptA[1] + ptB[1]) * 0.5)

    def _is_point_on_line(
            self,
            point: PointTyping.POINT,
            line: PointTyping.LINE,
            line_len: float | None = None,
            accuracy: int = 3
    ) -> bool:
        if not line_len:
            line_len = round(self._calc_line_length(line), accuracy)

        sums = round(self._calc_line_length((point, line[0])) + self._calc_line_length((point, line[1])), accuracy)

        return line_len == sums

    def _exact_matches(
            self, contours: np.ndarray, line: PointTyping.LINE
    ) -> Tuple[PointTyping.POINT, PointTyping.POINT] | None:
        matches: list[PointTyping.POINT] = list()
        accuracy: int = 3

        line_len = round(self._calc_line_length(line), accuracy)
        for contour in contours:
            for point in contour:
                if self._is_point_on_line(point, line, line_len, accuracy=accuracy):
                    matches.append(tuple(point))

        matches = sorted(matches, key=lambda p: p[0])

        return (matches[0], matches[-1]) if matches else None

    @staticmethod
    def _get_perp_coord(aX, aY, bX, bY, length=10000):
        vX = bX - aX
        vY = bY - aY

        mag = sqrt(vX * vX + vY * vY)
        vX = vX / mag
        vY = vY / mag
        temp = vX
        vX = 0 - vY
        vY = temp
        cX = bX + vX * length
        cY = bY + vY * length
        dX = bX - vX * length
        dY = bY - vY * length

        return int(cX), int(cY), int(dX), int(dY)

    def _near_matches(self, contours: np.ndarray, Oy: int, width: int) -> PointTyping.LINE:
        left = (0, Oy)
        right = (width, Oy)
        points = contours.tolist()
        close_L = dict()
        close_R = dict()

        for contour in points:
            point = contour[0]
            left_len = self._calc_line_length((left, point))
            right_len = self._calc_line_length((right, point))

            if not close_L or left_len < close_L['len']:
                close_L['len'] = left_len
                close_L['point'] = point

            if not close_R or right_len < close_R['len']:
                close_R['len'] = right_len
                close_R['point'] = point

        return close_L['point'], close_R['point']

    def _find_midline(self, contours: np.ndarray, Oy: int, width: int) -> PointTyping.LINE:
        # TODO calc point considering exact matches
        #  point = list()
        #  exact_matches = self._exact_match(contours, Oy)
        near_matches = self._near_matches(contours, Oy, width)

        return near_matches

    @staticmethod
    def _intersection(
            line1: PointTyping.LINE,
            line2: PointTyping.LINE,
    ) -> PointTyping.POINT | None:
        xdiff = (line1[0][0] - line1[1][0], line2[0][0] - line2[1][0])
        ydiff = (line1[0][1] - line1[1][1], line2[0][1] - line2[1][1])

        def det(a, b):
            return a[0] * b[1] - a[1] * b[0]

        div = det(xdiff, ydiff)
        if div == 0:
            return None

        d = (det(*line1), det(*line2))
        x = det(d, xdiff) / div
        y = det(d, ydiff) / div

        return round(x), round(y)

    @staticmethod
    def _find_dots(
            contours,
            img_height,
            img_width,
    ) -> tuple:
        top = (0, 0)
        bottom = (0, img_height)
        left = (img_width, 0)
        right = (0, 0)

        for contour in contours:
            for point in contour:

                if point[0] > right[0]:
                    right = point

                if point[0] < left[0]:
                    left = point

                if point[1] < bottom[1]:
                    bottom = point

                if point[1] > top[1]:
                    top = point

        return top, bottom, left, right

    def _find_left_borders(self) -> Tuple[PointTyping.POINT | None, PointTyping.POINT | None]:
        img_copy = deepcopy(self.img)
        height, width, _ = img_copy.shape

        height_cut = height // 2

        top_half = img_copy[:height_cut, :]
        bottom_half = img_copy[height_cut:, :]

        top_contour = self._draw_contour(*self.best, top_half)
        bottom_contour = self._draw_contour(*self.best, bottom_half)

        top_contour = top_contour["contours"] if top_contour else None
        bottom_contour = bottom_contour["contours"] if bottom_contour else None

        if any(
            [
                top_contour is None,
                bottom_contour is None,
            ]
        ):
            return None, None

        top_left = (width, 0)
        bottom_left = (width, 0)

        for contour in top_contour:
            for point in contour:
                if point[0] < top_left[0]:
                    top_left = point

        for contour in bottom_contour:
            for point in contour:
                if point[0] < bottom_left[0]:
                    bottom_left = point

        bottom_left = (bottom_left[0], bottom_left[1] + height_cut)

        return top_left, bottom_left

    @staticmethod
    def _draw_point(
            image,
            point_coord: Tuple[int, int],
            text: str,
            radius: int = 0,
            color: Tuple[int, int, int] = (255, 255, 255),
            thickness: int = 20,
            text_coord: Tuple[int, int] | None = None,
    ) -> None:
        cv2.circle(
            image,
            point_coord,
            radius=radius,
            color=color,
            thickness=thickness
        )
        cv2.putText(
            image,
            text,
            text_coord or [point_coord[0]-5, point_coord[1]-20],
            cv2.FONT_HERSHEY_SIMPLEX,
            0.6,
            color,
            2
        )

    def _coefficient_common(
            self,
            top: PointTyping.POINT,
            bottom: PointTyping.POINT,
            contours,
            img_height: int,
            img_width: int,
    ) -> tuple | None:
        line = (top, bottom)

        Oy = self._midpoint(*line)[1]
        midline = self._find_midline(contours, Oy, img_width)

        intersection = self._intersection(line, midline)
        if intersection is None \
                or not 0 <= intersection[0] <= img_width \
                or not 0 <= intersection[1] <= img_height:
            return None, self.img

        left_len = self._calc_line_length((midline[0], intersection))
        right_len = self._calc_line_length((midline[1], intersection))

        coefficient = left_len / right_len if right_len else 0.0
        result_image = deepcopy(self.img)

        # vertical line
        cv2.line(result_image, top, bottom, (0, 0, 0), thickness=3)

        if intersection:
            left_line = (midline[0], intersection)
            right_line = (midline[1], intersection)
            left_len = self._calc_line_length(left_line)
            right_len = self._calc_line_length(right_line)

            # left line (blue)
            cv2.line(result_image, *left_line, (0, 0, 255), 3)
            text_coord = self._midpoint(*left_line)
            cv2.putText(
                result_image,
                str(round(left_len / (left_len + right_len) * 100, 2)) + '%',
                (text_coord[0] - 20, text_coord[1] - 10),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.6,
                (255, 255, 255),
                2
            )

            # right line (green)
            cv2.line(result_image, *right_line, (0, 255, 0), 3)
            text_coord = self._midpoint(*right_line)
            cv2.putText(
                result_image,
                str(round(right_len / (left_len + right_len) * 100, 2)) + '%',
                (text_coord[0] - 20, text_coord[1] - 10),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.6,
                (255, 255, 255),
                2
            )

            # point A
            self._draw_point(result_image, bottom, 'A')

            # point B
            self._draw_point(result_image, top, 'B', text_coord=(top[0] + 20, top[1]))

            # point V
            self._draw_point(result_image, left_line[0], 'V')

            # point G
            self._draw_point(result_image, intersection, 'G', text_coord=(intersection[0] + 15, intersection[1] - 15))

            # point D
            d_coord = right_line[0]
            self._draw_point(result_image, d_coord, 'D')

        else:
            cv2.line(result_image, *midline, (255, 0,), 10)

        return coefficient, result_image

    def _coefficient_K(
            self,
            C: PointTyping.POINT,
            D: PointTyping.POINT,
            AB: PointTyping.LINE
    ) -> tuple:
        """
        C - верхний палец
        D - нижняя часть пятки
        AB - самая широкая часть ступни
        """
        d_AB = self._calc_line_length(AB)
        E = (AB[0][0] - AB[0][0] // 2, C[1])
        F = (AB[0][0] - AB[0][0] // 2, D[1])
        d_EF = self._calc_line_length([E, F])
        coefficient = d_AB / d_EF

        result_image = deepcopy(self.img)

        # line EF
        cv2.line(result_image, E, F, (0, 0, 0), 3)

        # line EC
        cv2.line(result_image, E, C, (0, 0, 0), 3)

        # line FD
        cv2.line(result_image, F, D, (0, 0, 0), 3)

        # line AB
        cv2.line(result_image, *AB, (255, 0, 0), 3)

        # point C
        self._draw_point(result_image, D, 'C')

        # point D
        self._draw_point(result_image, C, 'D')

        # point A
        self._draw_point(result_image, AB[0], 'A')

        # point B
        self._draw_point(result_image, AB[1], 'B')

        # point E
        self._draw_point(result_image, F, 'E')

        # point F
        self._draw_point(result_image, E, 'F')

        return coefficient, result_image

    def _coefficient_I(
            self,
            A: PointTyping.POINT,
            B: PointTyping.POINT,
            V: PointTyping.POINT,
            GD: PointTyping.LINE,
    ) -> tuple:
        """
        V - середина отрезка AB
        G - первое пересечение линии VD
        D - последнее пересечение линии VD
        """
        G, D = GD
        d_GD = self._calc_line_length([G, D])
        d_VD = self._calc_line_length([V, D])
        coefficient = d_GD / d_VD * 100

        result_image = deepcopy(self.img)

        # line AB
        cv2.line(result_image, A, B, (255, 255, 0), 3)

        # line VG
        cv2.line(result_image, V, G, (255, 0, 0), 3)

        # line GD
        cv2.line(result_image, G, D, (0, 255, 0), 3)

        # point A
        self._draw_point(result_image, A, 'A')

        # point B
        self._draw_point(result_image, B, 'B')

        # point V
        self._draw_point(result_image, V, 'V')

        # point G
        self._draw_point(result_image, G, 'G')

        # point D
        self._draw_point(result_image, D, 'D')

        return coefficient, result_image

    @staticmethod
    def _coefficient_alpha(A: PointTyping.POINT, B: PointTyping.POINT, C: PointTyping.POINT):
        k1 = abs((B[1] - A[1]) / (B[0] - A[0]))
        k2 = -((C[1] - B[1]) / (C[0] - B[0]))

        return (tan(abs((k1 - k2) / (1 + k1 * k2))) * 180) / pi

    @staticmethod
    def cv2_to_pil(image) -> Image:
        return Image.fromarray(cv2.cvtColor(image, cv2.COLOR_BGR2RGB))

    def calc_flatness(
            self,
            size: int | None = None,
            sides: int | None = None,
            arcLength: float | None = None,
    ) -> dict:
        if not (size is None or sides is None or arcLength is None):
            self.best = (size, sides, arcLength)

        size, sides, arcLength = self.best

        full_image = self._draw_contour(
            size=size,
            sides=sides,
            arcLength=arcLength,
        )
        if full_image is None:  # TODO костыль
            return {}

        full_contours = full_image['contours']
        full_img_width = full_image['width']
        full_img_height = full_image['height']

        full_top, full_bottom, full_left, full_right = (
            self._find_dots(full_contours, full_img_height, full_img_width)
        )

        # TODO костыль
        buff_img = deepcopy(self.img)
        for contour in full_contours:
            cv2.drawContours(buff_img, [contour], 0, color=[0, 0, 255], thickness=5)

        cv2.imwrite('./test_photo.jpg', buff_img)

        top_left, bottom_left = self._find_left_borders()

        if any(
            [
                full_contours is None,
                top_left is None,
                bottom_left is None,
            ]
        ):
            # raise Exception("HTTP_422_UNPROCESSABLE_ENTITY")
            return {}

        result_common, image_common = self._coefficient_common(
            top=full_top,
            bottom=full_bottom,
            contours=full_contours,
            img_height=full_img_height,
            img_width=full_img_width,
        )

        result_k, image_k = self._coefficient_K(
            C=full_top,
            D=full_bottom,
            AB=(full_left, full_right),
        )

        v = self._midpoint(top_left, bottom_left)
        cX, cY, dX, dY = self._get_perp_coord(
            aX=top_left[0],
            aY=top_left[1],
            bX=v[0],
            bY=v[1],
        )
        gd = self._exact_matches(contours=full_contours, line=((cX, cY), (dX, dY)))
        if gd is not None:
            result_i, image_i = self._coefficient_I(
                A=top_left,
                B=bottom_left,
                V=v,
                GD=gd,
            )
        else:
            gd = self._near_matches(contours=full_contours, Oy=abs(cY + dY) // 2, width=full_img_width)
            result_i, image_i = self._coefficient_I(
                A=top_left,
                B=bottom_left,
                V=v,
                GD=gd,
            )

        return {
            "coefficient_common": {
                "result": result_common,
                "image": self.cv2_to_pil(image_common),
            },
            "coefficient_K": {
                "result": result_k,
                "image": self.cv2_to_pil(image_k),
            },
            "coefficient_I": {
                "result": result_i,
                "image": self.cv2_to_pil(image_i),
            },
            "coefficient_alpha": self._coefficient_alpha(
                A=full_top,
                B=top_left,
                C=bottom_left,
            )
        }

    def _detect_square(self, image, params: dict[int, int, float]) -> bool:
        contours_dict = self._draw_contour(
            *params,
            img_copy=image,
        )

        return contours_dict is not None

    def calc_movement(
            self,
            size: int | None = None,
            sides: int | None = None,
            arcLength: float | None = None,
    ) -> dict[str, float]:
        if not (size and sides and arcLength):
            best = self.best
        else:
            best = (size, sides, arcLength)

        self.vid.collect()  # кадруем видео

        frames_path = '../frames/'
        frames = sorted(glob(frames_path + '*'))

        top_count, bottom_count, both_count = 0, 0, 0

        for count, frame in enumerate(frames):
            img = cv2.imread(frame)
            height, width, _ = img.shape

            height_cut = height // 2

            top_half = img[:height_cut, :]
            bottom_half = img[height_cut:, :]

            top = self._detect_square(top_half, best)  # type: ignore
            bottom = self._detect_square(bottom_half, best)  # type: ignore

            if top and bottom:
                both_count += 1
            elif top:
                top_count += 1
            elif bottom:
                bottom_count += 1

        total_count = top_count + bottom_count + both_count  # общее число кадров с прилегающей стопой

        return {
            "top": round(top_count / total_count * 100, 2),  # прилегает только носок
            "bottom": round(bottom_count / total_count * 100, 2),  # прилегает только пятка
            "both": round(both_count / total_count * 100, 2),  # прилегает, и носок, и пятка
        }