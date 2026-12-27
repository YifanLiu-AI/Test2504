"use strict";
const locator = makeDetector(FaceModels);
const classify = makeExpressionReader(ExpressionModel);
self.onmessage = ({ data: { gray, width, height } }) => {
  const { count, scores } = locator.detect(gray, width, height, classify);
  self.postMessage({ count, scores });
};
