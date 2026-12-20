import tempfile, unittest
from pathlib import Path
from cv_inspection.errors import ValidationError, ImageFormatError
from cv_inspection.geometry import Point, BoundingBox, Polygon, angle_degrees, line_angle_degrees
from cv_inspection.image import GrayImage, synthetic_part, rgb_to_gray

class TestGeometry(unittest.TestCase):
    def test_point_distance(self): self.assertAlmostEqual(Point(0,0).distance_to(Point(3,4)),5)
    def test_point_midpoint(self): self.assertEqual(Point(0,0).midpoint(Point(4,6)),Point(2,3))
    def test_box_area_perimeter_center(self):
        b=BoundingBox(2,3,10,4); self.assertEqual(b.area,40); self.assertEqual(b.perimeter,28)
        self.assertEqual(b.center,Point(7,5))
    def test_box_iou_identical(self): self.assertEqual(BoundingBox(0,0,10,10).iou(BoundingBox(0,0,10,10)),1)
    def test_box_iou_disjoint(self): self.assertEqual(BoundingBox(0,0,5,5).iou(BoundingBox(10,10,5,5)),0)
    def test_box_intersection_union(self):
        a,b=BoundingBox(0,0,10,10),BoundingBox(5,5,10,10)
        self.assertEqual(a.intersection(b).area,25); self.assertEqual(a.union(b).area,225)
    def test_box_contains_clip_expand(self):
        b=BoundingBox(-2,-2,10,10)
        self.assertTrue(BoundingBox(0,0,10,10).contains(Point(5,5)))
        self.assertEqual(b.clip(100,100),BoundingBox(0,0,8,8))
        self.assertEqual(BoundingBox(5,5,10,10).expand(2),BoundingBox(3,3,14,14))
    def test_box_invalid(self):
        with self.assertRaises(ValidationError): BoundingBox(0,0,-1,5)
    def test_polygon_area_centroid(self):
        p=Polygon((Point(0,0),Point(10,0),Point(10,10),Point(0,10)))
        self.assertEqual(p.area,100); self.assertEqual(p.centroid,Point(5,5)); self.assertEqual(p.perimeter,40)
    def test_angle_right(self):
        self.assertAlmostEqual(angle_degrees(Point(1,0),Point(0,0),Point(0,1)),90)
        self.assertAlmostEqual(line_angle_degrees(Point(0,0),Point(1,1)),45)

class TestImage(unittest.TestCase):
    def test_blank_and_dims(self):
        img=GrayImage.blank(8,6,128); self.assertEqual((img.width,img.height,img.size),(8,6,48))
        self.assertTrue(all(v==128 for v in img.flat()))
    def test_invalid_pixels(self):
        with self.assertRaises(ValidationError): GrayImage([[0,300]])
        with self.assertRaises(ValidationError): GrayImage([[0],[0,1]])
        with self.assertRaises(ValidationError): GrayImage([])
    def test_gradient_checkerboard(self):
        g=GrayImage.gradient(11,3); self.assertEqual(g.pixels[0][0],0); self.assertEqual(g.pixels[0][-1],255)
        c=GrayImage.checkerboard(16,16,cell=8); self.assertNotEqual(c.pixels[0][0],c.pixels[0][8])
    def test_draw_and_crop(self):
        img=GrayImage.blank(20,20,180); img.draw_rectangle(BoundingBox(2,2,5,5),30)
        self.assertEqual(img.get(3,3),30); self.assertEqual(img.crop(BoundingBox(2,2,5,5)).size,25)
        img.draw_circle(15,15,3,10); self.assertEqual(img.get(15,15),10)
        img.draw_line(0,19,19,19,0); self.assertEqual(img.get(10,19),0)
    def test_synthetic_deterministic(self):
        a=synthetic_part(defects=[{"kind":"rectangle","x":5,"y":5,"width":6,"height":4,"value":30}])
        b=synthetic_part(defects=[{"kind":"rectangle","x":5,"y":5,"width":6,"height":4,"value":30}])
        self.assertEqual(a,b); self.assertLess(a.get(6,6),60)
    def test_synthetic_bad_kind(self):
        with self.assertRaises(ValidationError): synthetic_part(defects=[{"kind":"blob"}])
    def test_pgm_roundtrip_ascii_and_binary(self):
        img=synthetic_part(16,12,defects=[{"kind":"circle","x":8,"y":6,"radius":3,"value":20}])
        with tempfile.TemporaryDirectory() as d:
            for binary in (False,True):
                path=str(Path(d)/f"img{binary}.pgm"); img.save_pgm(path,binary=binary)
                self.assertEqual(GrayImage.load_pgm(path),img)
    def test_pgm_bad_magic(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"x.pgm"; p.write_bytes(b"P9\n2 2\n255\n0 0 0 0")
            with self.assertRaises(ImageFormatError): GrayImage.load_pgm(str(p))
    def test_rgb_to_gray(self):
        img=rgb_to_gray([[(255,255,255),(0,0,0)]]); self.assertEqual(img.pixels,[[255,0]])
    def test_noise_and_dict_roundtrip(self):
        img=GrayImage.blank(10,10,100).add_noise(5,seed=1)
        self.assertTrue(all(95<=v<=105 for v in img.flat()))
        self.assertEqual(GrayImage.from_dict(img.to_dict()),img)

if __name__=="__main__": unittest.main()
