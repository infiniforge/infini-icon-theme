// Preserve canvas bounds, titles, references and SVG structure for AndroidSVG.
module.exports = {
  floatPrecision: 6,
  plugins: [
    'removeXMLProcInst',
    { name: 'convertPathData', params: { applyTransforms: false } },
  ],
};
