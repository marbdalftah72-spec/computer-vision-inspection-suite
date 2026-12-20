import unittest
from cv_inspection import preprocessing as pre
from cv_inspection import segmentation as seg
from cv_inspection import detection as det
from cv_inspection.geometry import BoundingBox, Point
from cv_inspection.image import GrayImage, synthetic_part

def defective():
    return synthetic_part(64,48,defects=[
        {"kind":"rectangle","x":10,"y":8,"width":12,"height":8,"value":30},
        {"kind":"circle","x":44,"y":34,"radius":6,"value":25}])

class TestPreprocessing(unittest.TestCase):
    def test_threshold_and_invert(self):
        img=GrayImage([[0,200],[100,255]])
        self.assertEqual(pre.threshold(img,128).pixels,[[0,255],[0,255]])
        self.assertEqual(pre.threshold(img,128,invert=True).pixels,[[255,0],[255,0]])
        self.assertEqual(pre.invert(img).pixels[0],[255,55])
    def test_normalize_and_equalize(self):
        img=GrayImage([[50,100],[150,200]])
        n=pre.normalize(img); self.assertEqual(min(n.flat()),0); self.assertEqual(max(n.flat()),255)
        e=pre.histogram_equalize(img); self.assertEqual(e.size,4)
    def test_histogram(self):
        h=pre.histogram(GrayImage([[0,0,255]])); self.assertEqual(h[0],2); self.assertEqual(h[255],1); self.assertEqual(sum(h),3)
    def test_blur_sharpen_median_preserve_size(self):
        img=defective()
        for fn in (pre.box_blur,pre.gaussian_blur,pre.sharpen,pre.median_filter):
            out=fn(img); self.assertEqual((out.width,out.height),(64,48))
    def test_morphology(self):
        img=pre.threshold(defective(),110,invert=True)
        self.assertLessEqual(sum(1 for v in pre.erode(img).flat() if v),
                             sum(1 for v in img.flat() if v))
        self.assertGreaterEqual(sum(1 for v in pre.dilate(img).flat() if v),
                                sum(1 for v in img.flat() if v))
        self.assertEqual(pre.opening(img).size,img.size)
        self.assertEqual(pre.closing(img).size,img.size)
    def test_transforms(self):
        img=GrayImage([[1,2,3],[4,5,6]])
        self.assertEqual(pre.flip_horizontal(img).pixels[0],[3,2,1])
        self.assertEqual(pre.flip_vertical(img).pixels[0],[4,5,6])
        r=pre.rotate90(img); self.assertEqual((r.width,r.height),(2,3))
        self.assertEqual(pre.rotate90(pre.rotate90(img)).pixels,[[6,5,4],[3,2,1]])
    def test_resize_pad_brightness_gamma(self):
        img=GrayImage.blank(10,10,100)
        self.assertEqual(pre.resize_nearest(img,5,20).height,20)
        self.assertEqual(pre.pad(img,2).width,14)
        self.assertEqual(pre.brightness(img,200).pixels[0][0],255)
        self.assertEqual(pre.gamma_correct(img,1.0),img)
        self.assertEqual(pre.downscale(img,2).width,5)

class TestSegmentation(unittest.TestCase):
    def test_otsu_bimodal(self):
        img=GrayImage([[20]*10+[220]*10 for _ in range(10)])
        t=seg.otsu_threshold(img); self.assertTrue(20<=t<220)
        self.assertAlmostEqual(seg.foreground_ratio(seg.otsu_segment(img,invert=True)),0.5)
    def test_adaptive_and_kmeans(self):
        img=defective()
        self.assertEqual(seg.adaptive_threshold(img).size,img.size)
        out,centers=seg.kmeans_segment(img,k=2)
        self.assertEqual(len(centers),2); self.assertLess(centers[0],centers[1]); self.assertEqual(out.size,img.size)
    def test_region_growing(self):
        img=GrayImage.blank(20,20,180); img.draw_rectangle(BoundingBox(5,5,6,6),30)
        mask=seg.region_growing(img,7,7,tolerance=10)
        self.assertEqual(seg.mask_area(mask),36)

class TestDetection(unittest.TestCase):
    def test_connected_components_and_blobs(self):
        binary=pre.threshold(defective(),110,invert=True)
        labels,components=det.connected_components(binary)
        self.assertEqual(len(components),2)
        blobs=det.find_blobs(binary,source=defective(),min_area=8)
        self.assertEqual(len(blobs),2)
        self.assertTrue(all(b.area>=8 and b.perimeter>0 for b in blobs))
        self.assertEqual(det.count_objects(binary,min_area=8),2)
        self.assertIsNotNone(det.largest_blob(binary))
    def test_blob_features(self):
        binary=pre.threshold(synthetic_part(defects=[
            {"kind":"rectangle","x":10,"y":10,"width":10,"height":10,"value":20}]),110,invert=True)
        blob=det.find_blobs(binary)[0]
        self.assertAlmostEqual(blob.fill_ratio,1.0); self.assertAlmostEqual(blob.aspect_ratio,1.0)
    def test_sobel_and_corners(self):
        img=GrayImage.blank(30,30,180); img.draw_rectangle(BoundingBox(10,10,10,10),20)
        edges=det.sobel_edges(img); self.assertGreater(max(edges.flat()),80)
        self.assertGreater(det.edge_density(img),0)
        self.assertGreater(len(det.find_corners(img,threshold_value=50)),0)
    def test_template_match(self):
        img=GrayImage.blank(20,20,180); img.draw_rectangle(BoundingBox(7,9,4,4),10)
        template=img.crop(BoundingBox(7,9,4,4))
        point,score=det.template_match(img,template)
        self.assertEqual(point,Point(7,9)); self.assertAlmostEqual(score,1.0)
    def test_nms(self):
        boxes=[BoundingBox(0,0,10,10),BoundingBox(1,1,10,10),BoundingBox(50,50,10,10)]
        kept=det.non_max_suppression(boxes,[0.9,0.8,0.7],iou_threshold=0.5)
        self.assertEqual(len(kept),2)

if __name__=="__main__": unittest.main()
