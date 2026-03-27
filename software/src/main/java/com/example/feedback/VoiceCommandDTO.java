package com.example.feedback;

/**
 * 用于封装语音识别那边发过来的识别结果（指令 + 置信度）。
 * Spring 会自动把 JSON 转成本 POJO。
 */
public class VoiceCommandDTO {
    private String command;
    private double confidence;
    private int uid;

    public VoiceCommandDTO() { }

    public String getCommand() {
        return command;
    }
    public void setCommand(String command) {
        this.command = command;
    }

    public double getConfidence() {
        return confidence;
    }
    public void setConfidence(double confidence) {
        this.confidence = confidence;
    }
    
    public int getUid() { 
    	return uid; 
    }
    public void setUid(int uid) { 
    	this.uid = uid; 
    }

    @Override
    public String toString() {
        return "VoiceCommandDTO{" +
                "command='" + command + '\'' +
                ", confidence=" + confidence +
                ", uid=" + uid +
                '}';
    }
}
