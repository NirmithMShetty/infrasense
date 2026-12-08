import cv2, sys, numpy as np
src, dst = sys.argv[1], sys.argv[2]
g = cv2.imread(src, 0)
bw = cv2.adaptiveThreshold(g, 255, cv2.ADAPTIVE_THRESH_MEAN_C, cv2.THRESH_BINARY_INV, 25, 15)
h = cv2.morphologyEx(bw, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_RECT, (60, 1)))
v = cv2.morphologyEx(bw, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_RECT, (1, 60)))
lines = cv2.dilate(h | v, np.ones((3, 3), np.uint8))
out = 255 - (bw & ~lines)
cv2.imwrite(dst, out)
