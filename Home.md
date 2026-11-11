# 선잘알 - 선물 좀 아는 AI

### 프로젝트 기간: 2026.08.24 ~ 2026.11.17 <br>
### [서비스 바로가기](https://www.seonjalal.com/)

[MVP1시연영상](https://github.com/user-attachments/assets/1d62dd82-bf76-49f2-a2d8-2fe2df579d06)

<br>

##  목차
> - [프로젝트 소개](#프로젝트-소개)
> - [주요 기능](#주요-기능)
> - [팀원 소개](#팀원-소개)
> - [기술 스택](#기술-스택)
> - [개발 일정](#개발-일정)
> - [아키텍처 구조](#아키텍처-구조)
> - [API 명세서](#api-명세서)
> - [하위 위키 보기](#하위-위키-보기)




<br>

## 프로젝트 소개
- **이름**: 선잘알 — 선물 좀 아는 AI
- **한 줄 소개**: 상대의 상황·예산·이력을 반영해 중복은 줄이고, 더 잘 맞는 선물을 추천하는 맞춤형 선물 서비스
- **목표**: 상대의 취향·상황·예산과 선물 이력을 고려해, 중복은 줄이고 더 잘 맞는 선물을 추천해주는 맞춤형 선물 서비스 구현
<br>

## 주요 기능
- **AI 상황 맞춤 선물 추천** — 관계, 목적, 예산, 관심사를 자연어로 입력하면 적합한 선물을 추천.
- **Anti-Wishlist** — 비선호 카테고리와 수령 이력을 반영해 원하지 않거나 이미 받은 선물을 추천에서 낮추고, “이미 받은 적 있어요”와 대체 상품을 안내
- **실시간 중복 선물 방지** — 생일 등 특정 기간의 수령 이력을 실시간으로 반영. 이미 받은 상품을 고르면 중복 사실과 대체 상품을 즉시 안내하고, 아직 받지 않은 상품 위주로 개인화 추천

<br>

## 팀원 소개

| 이름 | 역할 | 주요 업무 |
|------------------|------|------------|
| Ava | Full Stack | 중복 방지 등 서비스 기능 |
| Neo | Full Stack | 중복 방지 등 서비스 기능 |
| Theo | Full Stack | 중복 방지 등 서비스 기능 |
| Emet | AI, 팀장 | 상황 맞춤 추천, 선물 조합, 이력 기반 개인화 |
| Dylan | AI | 상황 맞춤 추천, 선물 조합, 이력 기반 개인화 |
| Peter | Cloud | 인프라 설계 |

<br>

## 기술 스택

| 분류 | 기술 |
|------|------|
| Frontend | 미정 |
| Backend | 미정 |
| AI | 미정 |
| DevOps | 미정 |

<br>

## 개발 일정

| 기간 | 주요 작업 |
|------|-----------|
| 08/24 | 아이데이션 |
| 08/24 ~ | 기획 |
| 08/31 ~ 09/10 | 설계 |
| 09/14 ~ 09/25 | 개발 |
| 09/28 | V1 배포 |
| ~ 11/17 | 테스팅 및 배포 |

**기능 개발 우선순위**

| 영역 | 우선순위 |
|------|----------|
| AI | Anti-Wishlist → 상황 맞춤 추천 |
| Backend | |
| Cloud | 인프라 설계 |

<br>

## 아키텍처 구조
<img width="auto" height="auto" alt="seonjalal-v2-production-architecture-az-placement-2026-10-22" src="https://github.com/user-attachments/assets/c7c6ac19-b21e-47f2-939f-1147dfea6d5b" />

<br>

## API 명세서
- [Google Sheet](https://docs.google.com/spreadsheets/d/1XOZnXAud8XNKR1QaoxsG7l7bxTVFgEqa4VTBkC3sKCs/edit?usp=sharing)

<br>

## 하위 위키 보기
- [[Frontend Wiki|Frontend-Wiki]]
- [[Backend Wiki|Backend-Wiki]]
- [[AI Wiki|AI-Wiki]]
- [[Cloud Wiki|Cloud-Wiki]]
