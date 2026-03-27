package com.example.feedback;

import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.http.HttpEntity;
import org.springframework.http.HttpHeaders;
import org.springframework.http.MediaType;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.*;
import org.springframework.web.client.RestTemplate;

import java.util.HashMap;
import java.util.Map;

/**
 * 这个 Controller 负责接收语音识别模块的 HTTP POST 请求，
 * 并将指令转发给另一个 Java 项目进行处理。
 */
@RestController
@RequestMapping("/api/voice")
public class VoiceCommandController {

    private final RestTemplate restTemplate;

    // 目标项目的接口地址，请替换成实际地址
    private final String targetUrl = "http://localhost:8080/speech";
    
    // 语音识别服务状态
    private volatile boolean speechServiceRunning = false;
    private volatile String lastCommand = "";
    private volatile double lastConfidence = 0.0;
    private volatile long lastCommandTime = 0;

    @Autowired
    public VoiceCommandController(RestTemplate restTemplate) {
        this.restTemplate = restTemplate;
    }

    /**
     * 语音识别模型每次识别到一句有效指令后，就向这里发送 POST 请求，
     * 请求体是 JSON 格式：{ "command": "...", "confidence": 0.xx }
     */
    @PostMapping("/command")
    public ResponseEntity<Void> receiveVoiceCommand(@RequestBody VoiceCommandDTO dto) {
        dto.setUid(1);
        System.out.println("收到语音指令: " + dto);

        // 更新最后的指令信息
        this.lastCommand = dto.getCommand();
        this.lastConfidence = dto.getConfidence();
        this.lastCommandTime = System.currentTimeMillis();

        // 构造请求头，声明发送 JSON
        HttpHeaders headers = new HttpHeaders();
        headers.setContentType(MediaType.APPLICATION_JSON);

        // 把 DTO 包装成请求实体
        HttpEntity<VoiceCommandDTO> request = new HttpEntity<>(dto, headers);

        try {
            // 发送 POST 请求给另一个项目
            restTemplate.postForEntity(targetUrl, request, Void.class);
            System.out.println("成功转发语音指令到目标系统");
        } catch (Exception e) {
            System.err.println("转发语音指令失败: " + e.getMessage());
        }

        // 返回 200 OK
        return ResponseEntity.ok().build();
    }

    /**
     * 启动语音识别服务
     */
    @PostMapping("/start")
    public ResponseEntity<Map<String, Object>> startSpeechService(@RequestBody(required = false) Map<String, String> request) {
        Map<String, Object> response = new HashMap<>();
        
        try {
            if (speechServiceRunning) {
                response.put("success", true);
                response.put("message", "语音识别服务已经在运行中");
                response.put("status", "ALREADY_RUNNING");
            } else {
                // 这里可以添加实际启动Python语音服务的逻辑
                // 例如：通过ProcessBuilder启动Python脚本
                speechServiceRunning = true;
                response.put("success", true);
                response.put("message", "语音识别服务启动成功");
                response.put("status", "STARTED");
                System.out.println("语音识别服务已启动");
            }
            
            response.put("timestamp", System.currentTimeMillis());
            return ResponseEntity.ok(response);
            
        } catch (Exception e) {
            response.put("success", false);
            response.put("message", "启动语音识别服务失败: " + e.getMessage());
            response.put("status", "ERROR");
            return ResponseEntity.status(500).body(response);
        }
    }

    /**
     * 停止语音识别服务
     */
    @PostMapping("/stop")
    public ResponseEntity<Map<String, Object>> stopSpeechService(@RequestBody(required = false) Map<String, String> request) {
        Map<String, Object> response = new HashMap<>();
        
        try {
            if (!speechServiceRunning) {
                response.put("success", true);
                response.put("message", "语音识别服务已经停止");
                response.put("status", "ALREADY_STOPPED");
            } else {
                // 这里可以添加实际停止Python语音服务的逻辑
                speechServiceRunning = false;
                lastCommand = "";
                lastConfidence = 0.0;
                lastCommandTime = 0;
                response.put("success", true);
                response.put("message", "语音识别服务停止成功");
                response.put("status", "STOPPED");
                System.out.println("语音识别服务已停止");
            }
            
            response.put("timestamp", System.currentTimeMillis());
            return ResponseEntity.ok(response);
            
        } catch (Exception e) {
            response.put("success", false);
            response.put("message", "停止语音识别服务失败: " + e.getMessage());
            response.put("status", "ERROR");
            return ResponseEntity.status(500).body(response);
        }
    }

    /**
     * 获取语音识别服务状态
     */
    @GetMapping("/status")
    public ResponseEntity<Map<String, Object>> getSpeechServiceStatus() {
        Map<String, Object> response = new HashMap<>();
        
        try {
            response.put("success", true);
            response.put("running", speechServiceRunning);
            response.put("status", speechServiceRunning ? "RUNNING" : "STOPPED");
            response.put("lastCommand", lastCommand);
            response.put("lastConfidence", lastConfidence);
            response.put("lastCommandTime", lastCommandTime);
            response.put("timestamp", System.currentTimeMillis());
            
            return ResponseEntity.ok(response);
            
        } catch (Exception e) {
            response.put("success", false);
            response.put("message", "获取语音识别服务状态失败: " + e.getMessage());
            return ResponseEntity.status(500).body(response);
        }
    }
}
