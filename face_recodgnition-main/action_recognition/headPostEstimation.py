# _*_ encoding: utf-8 _*_
# __author__ = 'lx'
import cv2
import numpy as np
import paddlehub as hub
from paddlehub.common.logger import logger
import time
import math
import os


class HeadPostEstimation(object):
    """
    头部姿态识别
    """
    NOD_ACTION = 1
    SHAKE_ACTION = 2

    def __init__(self, face_detector=None):
        self.img_size = None
        self.index_action = {0: [self.NOD_ACTION], 1: [self.SHAKE_ACTION]}
        self.module = hub.Module(name="face_landmark_localization")
        # 头部3D关键点坐标
        self.model_points = np.array([
            [6.825897, 6.760612, 4.402142],
            [1.330353, 7.122144, 6.903745],
            [-1.330353, 7.122144, 6.903745],
            [-6.825897, 6.760612, 4.402142],
            [5.311432, 5.485328, 3.987654],
            [1.789930, 5.393625, 4.413414],
            [-1.789930, 5.393625, 4.413414],
            [-5.311432, 5.485328, 3.987654],
            [2.005628, 1.409845, 6.165652],
            [-2.005628, 1.409845, 6.165652],
            [2.774015, -2.080775, 5.048531],
            [-2.774015, -2.080775, 5.048531],
            [0.000000, -3.116408, 6.097667],
            [0.000000, -7.415691, 4.070434],
            [-7.308957, 0.913869, 0.000000],
            [7.308957, 0.913869, 0.000000],
            [0.746313, 0.348381, 6.263227],
            [0.000000, 0.000000, 6.763430],
            [-0.746313, 0.348381, 6.263227],
        ], dtype='float')

        # 点头动作index是0， 摇头动作index是1
        # 当连续30帧上下点头动作幅度超过10度时，认为发生了点头动作
        # 当连续30帧上下点头动作幅度超过30度时，认为发生了摇头动作，由于摇头动作较为敏感，故所需幅度更大
        self._index_action = {0: 'nod', 1: 'shake'}
        self._frame_window_size = 3
        # 降低点头动作的阈值
        self._pose_threshold = {0: 20 / 180 * math.pi,
                                1: 30 / 180 * math.pi}
        # 头部3D投影点
        self.reprojectsrc = np.float32([
            [10.0, 10.0, 10.0],
            [10.0, 10.0, -10.0],
            [10.0, -10.0, -10.0],
            [10.0, -10.0, 10.0],
            [-10.0, 10.0, 10.0],
            [-10.0, 10.0, -10.0],
            [-10.0, -10.0, -10.0],
            [-10.0, -10.0, 10.0]])
        # 头部3D投影点连线
        self.line_pairs = [
            [0, 1], [1, 2], [2, 3], [3, 0],
            [4, 5], [5, 6], [6, 7], [7, 4],
            [0, 4], [1, 5], [2, 6], [3, 7]
        ]

        self.index = 0

    @property
    def frame_window_size(self):
        return self._frame_window_size

    @frame_window_size.setter
    def frame_window_size(self, value):
        assert isinstance(value, int)
        self._frame_window_size = value

    @property
    def pose_threshold(self):  # 姿势阈值
        return self._pose_threshold

    @pose_threshold.setter
    def pose_threshold(self, dict_value):
        assert list(dict_value.keys()) == [0, 1, 2]
        self._pose_threshold = dict_value

    def get_face_landmark(self, image):
        """
        预测人脸的68个关键点坐标
        images(ndarray): 单张图片的像素数据
        """
        try:
            # 选择GPU运行，use_gpu=True，并且在运行整个教程代码之前设置CUDA_VISIBLE_DEVICES环境变量
            res = self.module.keypoint_detection(images=[image], use_gpu=False, visualization=False)
            # logger.info('Get face_landmark success')
            return True, res[0]['data'][0]
        except Exception as e:
            logger.error("Get face landmark localization failed! Exception: %s " % e)
            return False, None

    def get_image_points_from_landmark(self, face_landmark):
        """
        从face_landmark_localization的检测结果抽取姿态估计需要的点坐标
        """
        image_points = np.array([
            face_landmark[17], face_landmark[21],
            face_landmark[22], face_landmark[26],
            face_landmark[36], face_landmark[39],
            face_landmark[42], face_landmark[45],
            face_landmark[31], face_landmark[35],
            face_landmark[48], face_landmark[54],
            face_landmark[57], face_landmark[8],
            face_landmark[14], face_landmark[2],
            face_landmark[32], face_landmark[33],
            face_landmark[34],
        ], dtype='float')
        return image_points

    def caculate_pose_vector(self, image_points):
        """
        获取旋转向量和平移向量
        """
        # 相机视角
        center = (self.img_size[1] / 2, self.img_size[0] / 2)
        focal_length = center[0] / np.tan(60 / 2 * np.pi / 180)  # 焦距？
        camera_matrix = np.array([  # 相机矩阵
            [focal_length, 0, center[0]],
            [0, focal_length, center[1]],
            [0, 0, 1]],
            dtype="float")
        # 假设没有畸变
        dist_coeffs = np.zeros((4, 1))
        # array([[ 0.],[ 0.],[ 0.],[ 0.]])
        # https://www.jianshu.com/p/fb4e574f5574    OpenCV-Python教程:47.姿态估计
        # https://blog.csdn.net/qq_36187544/article/details/102626629    cv2.solvePnP获取相机姿态
        success, rotation_vector, translation_vector = cv2.solvePnP(self.model_points,
                                                                    image_points,
                                                                    camera_matrix,
                                                                    dist_coeffs)

        reprojectdst, _ = cv2.projectPoints(self.reprojectsrc, rotation_vector, translation_vector, camera_matrix,
                                            dist_coeffs)

        return success, rotation_vector, translation_vector, camera_matrix, dist_coeffs, reprojectdst

    def caculate_euler_angle(self, rotation_vector, translation_vector):
        """
        将旋转/平移向量转换为欧拉角
        """
        rvec_matrix = cv2.Rodrigues(rotation_vector)[0]
        proj_matrix = np.hstack((rvec_matrix, translation_vector))
        euler_angles = cv2.decomposeProjectionMatrix(proj_matrix)[6]
        pitch, yaw, roll = [math.radians(_) for _ in euler_angles]
        # Pitch：三维旋转之俯仰角度
        # Roll：平面内旋转角
        # Yaw：三维旋转之左右旋转角
        return pitch, yaw, roll

    def classify_pose_in_euler_angles(self, video, camera_path, poses=3):
        """
        根据欧拉角分类头部姿态(点头nod/摇头shake)
        video 表示不断产生图片的生成器
        pose=1 表示识别点头动作
        pose=2 表示识别摇头动作
        pose=3 表示识别点头和摇头动作
        """
        frames_euler = []
        for index, img in enumerate(video(camera_path), start=1):
            self.img_size = img.shape
            success, face_landmark = self.get_face_landmark(img)

            for i, action in enumerate(self.index_action):
                if i == 0:
                    self.index_action[action].append((20, int(self.img_size[0] / 2 + 110)))
                elif i == 1:
                    self.index_action[action].append((120, int(self.img_size[0] / 2 + 110)))

            if not success:
                logger.info("Get face landmark localization failed! Please check your image!")
                continue

            image_points = self.get_image_points_from_landmark(face_landmark)
            success, rotation_vector, translation_vector, camera_matrix, dist_coeffs, reprojectdst = self.caculate_pose_vector(
                image_points)

            if not success:
                logger.info("Get rotation and translation vectors failed!")
                continue

            # 计算头部欧拉角
            pitch, yaw, roll = self.caculate_euler_angle(rotation_vector, translation_vector)
            # frames_euler.append([index, img, pitch, yaw, roll])
            frames_euler.append([index, pitch, yaw, roll])
            # print('frames_euler list:',len(frames_euler))
            # 转换成摄像头可显示的格式
            # img_rgb = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
            if len(frames_euler) > self.frame_window_size:  # 暂时不知
                # 比较当前头部动作欧拉角与过去的欧拉角，只有动作幅度幅度超过阈值，则判定发生相应的动作
                # pitch值用来判断点头动作
                # yaw值用来判断摇头动作
                euler_list = frames_euler[-self.frame_window_size:]
                # 考虑异步 todo
                res = self.judge_pose_by_euler_list(pitch, yaw, roll, poses, euler_list)
                if res is not None:
                    frames_euler = []
                    pass
                    # print(res)
                    # break
                    # return res
                else:
                    # 丢弃过时的视频帧
                    frames_euler.pop(0)
            cv2.imshow('Face', img)

    def judge_pose_by_euler_list(self, pitch, yaw, roll, poses, euler_list):
        current = [pitch, yaw, roll]
        tmp = [abs(pitch), abs(yaw)]
        if poses == 1:
            max_index = 0
        elif poses == 2:
            max_index = 1
        else:
            max_index = tmp.index(max(tmp))
        max_probability_action = self.index_action[max_index][0]  # 点头或摇头
        for start_idx, p, y, r in euler_list[0:int(self.frame_window_size / 2)]:
            start = [p, y, r]

            if poses and abs(start[max_index] - current[max_index]) >= self.pose_threshold[max_index]:
                # 如果某动作旋转角度大于其相对应的阈值
                print(tmp)

                # 摇头发生时即可更换脸谱
                if self._index_action[max_index] == 'shake':
                    print('-------发生摇头------')
                if self._index_action[max_index] == 'nod':
                    print('-------发生点头------')
                # del euler_list
                return True
                # yield {self._index_action[max_index]: [(start_idx, start_img), (index, img)]}
                # break
        return None

    def detect_pose_by_img_list(self, img_list, poses=3):
        # 确保img_size被设置
        if not self.img_size and img_list:
            self.img_size = img_list[0].shape

        frames_euler = []
        # 使用初始化后的img_size
        index_action = {0: [self.NOD_ACTION, (20, int(self.img_size[0] / 2 + 110))],
                        1: [self.SHAKE_ACTION, (120, int(self.img_size[0] / 2 + 110))]}

        detection_stats = {"total_frames": 0, "landmark_success": 0, "pose_success": 0}
        consecutive_fails = 0

        # 后续代码保持不变...

        for index, img in enumerate(img_list, start=1):
            detection_stats["total_frames"] += 1
            # print(f'[DEBUG] Processing frame {index}/{len(img_list)}')

            self.img_size = img.shape

            # 检测面部关键点
            success, face_landmark = self.get_face_landmark(img)

            if success:
                detection_stats["landmark_success"] += 1
                consecutive_fails = 0
                # print('[INFO] 成功检测到面部关键点')

                # 绘制关键点
                if face_landmark is not None and len(face_landmark) > 0:
                    for point in face_landmark:
                        x, y = int(point[0]), int(point[1])
                        # cv2.circle(img, (x, y), 2, (0, 255, 0), -1)

                # 显示检测状态
                status_text = "Landmark: OK"
                # cv2.putText(img, status_text, (10, 30),
                #             cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
            else:
                consecutive_fails += 1
                print(f'[WARNING] 面部关键点检测失败 (连续失败: {consecutive_fails})')

                # 显示检测状态
                status_text = f"Landmark: FAIL ({consecutive_fails})"
                # cv2.putText(img, status_text, (10, 30),
                #             cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 255), 2)

                # 如果连续多次检测失败，显示提示
                if consecutive_fails > 10:
                    cv2.putText(img, "请将面部对准摄像头", (int(self.img_size[1] / 2 - 100), int(self.img_size[0] / 2)),
                                cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 0, 255), 2)

                # cv2.imshow('Face', img)
                if cv2.waitKey(30) & 0xFF == 27:
                    break
                continue

            # 提取面部特征点
            image_points = self.get_image_points_from_landmark(face_landmark)

            # 使用默认相机参数（如果没有有效参数）
            if not hasattr(self, 'camera_matrix') or self.camera_matrix is None:
                # print('[INFO] 使用默认相机内参矩阵')
                self.camera_matrix = np.array([
                    [self.img_size[1], 0, self.img_size[1] / 2],
                    [0, self.img_size[1], self.img_size[0] / 2],
                    [0, 0, 1]
                ], dtype=np.float32)

            if not hasattr(self, 'dist_coeffs') or self.dist_coeffs is None:
                # print('[INFO] 使用默认畸变系数')
                self.dist_coeffs = np.zeros((4, 1), dtype=np.float32)

            # 计算姿态向量
            success, rotation_vector, translation_vector, camera_matrix, dist_coeffs, reprojectdst = self.caculate_pose_vector(
                image_points)

            if success:
                detection_stats["pose_success"] += 1
                # print('[INFO] 成功计算姿态向量')

                # 绘制姿态计算状态
                # cv2.putText(img, "Pose: OK", (10, 60),
                #             cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)

                # 绘制姿态线
                try:
                    self.draw_pose_lines(img, rotation_vector, translation_vector, camera_matrix, dist_coeffs)
                    # cv2.putText(img, "Axis: OK", (10, 120),
                    #             cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
                except Exception as e:
                    print(f'[ERROR] 绘制姿态线失败: {str(e)}')
                    # cv2.putText(img, "Axis: FAIL", (10, 120),
                    #             cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 255), 2)
            else:
                print('[WARNING] 姿态向量计算失败')
                # cv2.putText(img, "Pose: FAIL", (10, 60),
                #             cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 255), 2)
                # cv2.imshow('Face', img)
                if cv2.waitKey(30) & 0xFF == 27:
                    break
                continue

            # 计算头部欧拉角
            pitch, yaw, roll = self.caculate_euler_angle(rotation_vector, translation_vector)
            frames_euler.append([index, img, pitch, yaw, roll])

            # 显示当前欧拉角
            angle_text = f'Pitch: {pitch:.1f}, Yaw: {yaw:.1f}, Roll: {roll:.1f}'
            # cv2.putText(img, angle_text, (10, 90),
            #             cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 0), 2)

            # 显示当前检测统计
            stats_text = f'Frames: {detection_stats["total_frames"]}, ' \
                         f'Landmark: {detection_stats["landmark_success"]}, ' \
                         f'Pose: {detection_stats["pose_success"]}'
            # cv2.putText(img, stats_text, (10, self.img_size[0] - 10),
            #             cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)

            # print(f'[DEBUG] 当前欧拉角 - Pitch: {pitch:.2f}, Yaw: {yaw:.2f}, Roll: {roll:.2f}')

            # 显示动作阈值
            # cv2.putText(img, f'Pitch Threshold: {self.pose_threshold[0]:.1f}', index_action[0][1],
            #             cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 255), 1)
            # cv2.putText(img, f'Yaw Threshold: {self.pose_threshold[1]:.1f}', index_action[1][1],
            #             cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 255), 1)

            # 姿态检测逻辑
            if len(frames_euler) > self.frame_window_size:
                current = [pitch, yaw, roll]
                tmp = [abs(pitch), abs(yaw)]
                max_index = tmp.index(max(tmp))
                max_probability_action = index_action[max_index][0]

                # print(f'[DEBUG] 当前最大动作: {self._index_action[max_index]}, 值: {tmp[max_index]:.2f}')

                # 绘制当前可能的动作类型
                action_type = f"Possible: {self._index_action[max_index].upper()}"
                # cv2.putText(img, action_type, (int(self.img_size[1] / 2 - 100), 60),
                #             cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 165, 0), 2)

                # 遍历历史帧进行比较
                detected_action = False
                for start_idx, start_img, p, y, r in frames_euler[0:int(self.frame_window_size / 2)]:
                    start = [p, y, r]
                    angle_diff = abs(start[max_index] - current[max_index])

                    # print(
                    #     f'[DEBUG] 与帧 {start_idx} 的角度差: {angle_diff:.2f}, 阈值: {self.pose_threshold[max_index]}')

                    # 绘制与历史帧的角度差
                    # cv2.putText(img, f'Max Diff: {angle_diff:.1f}', (int(self.img_size[1] / 2 - 100), 90),
                    #             cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 165, 0), 2)

                    if poses  and angle_diff >= self.pose_threshold[max_index]:
                        # 绘制检测到的动作
                        action_text = f"DETECTED: {self._index_action[max_index].upper()} ({angle_diff:.1f})"
                        # cv2.putText(img, action_text, (int(self.img_size[1] / 2 - 120), 30),
                        #             cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 0), 2)

                        print(f'[INFO] 检测到 {self._index_action[max_index]} 动作! 角度差: {angle_diff:.2f}')

                        # 显示检测结果300ms
                        # cv2.imshow('Face', img)
                        cv2.waitKey(300)

                        frames_euler = []  # 清空欧拉角度列表

                        if self._index_action[max_index] == 'shake':
                            return True, 1
                        elif self._index_action[max_index] == 'nod':
                            return True, 0
                        break
                else:
                    # 丢弃过时的视频帧
                    frames_euler.pop(0)
            # else:
                # 显示正在收集帧的提示
                # cv2.putText(img, f'Collecting frames: {len(frames_euler)}/{self.frame_window_size}',
                #             (int(self.img_size[1] / 2 - 120), self.img_size[0] - 40),
                #             cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 0), 1)

            # cv2.imshow('Face', img)
            if cv2.waitKey(30) & 0xFF == 27:
                break

        # 输出最终检测统计
        # print(f'[STATS] 处理完成 - 总帧数: {detection_stats["total_frames"]}, ' \
        #       f'关键点检测成功率: {detection_stats["landmark_success"] / detection_stats["total_frames"]:.2%}, ' \
        #       f'姿态计算成功率: {detection_stats["pose_success"] / detection_stats["total_frames"]:.2%}')

        return False, None

    def draw_pose_lines(self, img, rotation_vector, translation_vector, camera_matrix, dist_coeffs):
        """在图像上绘制3D姿态坐标轴"""
        # print('[DEBUG] 绘制姿态线...')

        # 定义坐标轴点
        axis_points = np.float32([[50, 0, 0], [0, 50, 0], [0, 0, 50], [0, 0, 0]])

        try:
            # 投影3D点到图像平面
            imgpts, jac = cv2.projectPoints(axis_points, rotation_vector, translation_vector, camera_matrix,
                                            dist_coeffs)
            imgpts = np.int32(imgpts).reshape(-1, 2)

            # 检查投影点是否有效
            valid = True
            for point in imgpts:
                if not (0 <= point[0] < self.img_size[1] and 0 <= point[1] < self.img_size[0]):
                    valid = False
                    break

            if not valid:
                # print('[WARNING] 投影点超出图像边界，无法绘制姿态线')
                return

            # 绘制坐标轴
            cv2.line(img, tuple(imgpts[3]), tuple(imgpts[0]), (0, 0, 255), 3)  # X轴(红色)
            cv2.line(img, tuple(imgpts[3]), tuple(imgpts[1]), (0, 255, 0), 3)  # Y轴(绿色)
            cv2.line(img, tuple(imgpts[3]), tuple(imgpts[2]), (255, 0, 0), 3)  # Z轴(蓝色)

            # 绘制面部中心点
            cv2.circle(img, tuple(imgpts[3]), 5, (255, 255, 0), -1)

            print('[DEBUG] 姿态线绘制成功')

        except Exception as e:
            print(f'[ERROR] 投影3D点时出错: {str(e)}')
            raise
