import os
from glob import glob

import cv2


class Video:
    def __init__(self, path: str) -> None:
        video = cv2.VideoCapture(path)

        if video is None:
            raise FileNotFoundError()

        self._path = path
        self._video = video

    def collect(self) -> int:
        video = self._video
        count = 0
        success = True

        frames = '../frames/'
        if not os.path.isdir(frames):
            os.mkdir(frames)
        files = glob(frames + '*')
        for f in files:
            os.remove(f)

        while success:
            success, image = video.read()
            # print('read a new frame:',success)
            # if count % fps == 0:  # достаем 1 кадр в секунду
            name = frames + 'frame' + str(count).zfill(8) + '.png'
            if success:
                cv2.imwrite(name, image)

            count += 1

        return count