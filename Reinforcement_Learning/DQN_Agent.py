import torch
import torch.nn as nn
import random
from collections import deque
import numpy as np


class DQN(nn.Module):
    def __init__(self, state_dim, action_dim):
        super().__init__()

        self.net = nn.Sequential(
            nn.Linear(state_dim, 256),
            nn.LayerNorm(256),
            nn.ReLU(),
            nn.Linear(256, 256),
            nn.LayerNorm(256),
            nn.ReLU(),
            nn.Linear(256, action_dim)
        )

    def forward(self, x):
        return self.net(x)


class DQNAgent:
    def __init__(self, state_dim, action_dim, num_launchers, gamma, lr, 
                 batch_size, buffer_size, epsilon, epsilon_min, epsilon_decay):

        self.device = torch.device("cpu")

        self.num_launchers = num_launchers
        self.action_dim = action_dim
        self.model = DQN(state_dim, num_launchers * action_dim).to(self.device)
        self.target_model = DQN(state_dim, num_launchers * action_dim).to(self.device)
        self.target_model.load_state_dict(self.model.state_dict())
        self.target_model.eval()

        self.loss_function = nn.HuberLoss()
        self.optimizer = torch.optim.Adam(self.model.parameters(), lr=lr)
        self.memory = deque(maxlen=buffer_size)

        self.batch_size = batch_size
        self.gamma = gamma
        self.epsilon = epsilon
        self.epsilon_min = epsilon_min
        self.epsilon_decay = epsilon_decay

    def act(self, state, valid_actions_mask):
        state = torch.FloatTensor(state).unsqueeze(0).to(self.device)

        with torch.no_grad():
            q_values = self.model(state).view(self.num_launchers, self.action_dim).cpu().numpy()

        q_values[~valid_actions_mask] = -1e9

        actions = []
        for l in range(self.num_launchers):
            if random.random() < self.epsilon:
                valid_indices = np.where(valid_actions_mask[l])[0]
                if len(valid_indices) > 0:
                    actions.append(int(random.choice(valid_indices)))
                else:
                    actions.append(2 * (self.action_dim // 2))
            else:
                actions.append(int(np.argmax(q_values[l])))

        return actions

    def store(self, transition):
        self.memory.append(transition)

    def train_step(self):
        if len(self.memory) < self.batch_size:
            return

        batch = random.sample(self.memory, self.batch_size)
        states, actions, rewards, next_states, dones, next_masks = zip(*batch)

        states = torch.FloatTensor(np.array(states)).to(self.device)
        next_states = torch.FloatTensor(np.array(next_states)).to(self.device)
        actions = torch.LongTensor(np.array(actions)).to(self.device)
        rewards = torch.FloatTensor(np.array(rewards)).unsqueeze(1).to(self.device)
        dones = torch.FloatTensor(np.array(dones)).unsqueeze(1).to(self.device)
        next_masks = torch.BoolTensor(np.array(next_masks)).to(self.device)

        # Q(s, a)
        q_values = self.model(states).view(-1, self.num_launchers, self.action_dim)
        q_value = q_values.gather(2, actions.unsqueeze(2)).squeeze(2)

        # Q(s', a')
        with torch.no_grad():
            next_q_values = self.target_model(next_states).view(-1, self.num_launchers, self.action_dim)
            next_q_values[~next_masks] = -1e9
            next_q_value = next_q_values.max(dim=2)[0]

        target = rewards + self.gamma * next_q_value * (1 - dones)

        # Huber loss
        loss = self.loss_function(q_value, target.detach())
        self.optimizer.zero_grad()
        loss.backward()

        torch.nn.utils.clip_grad_norm_(self.model.parameters(), 1)
        self.optimizer.step()

        self.epsilon = self.epsilon_min + (
            self.epsilon - self.epsilon_min
        ) * self.epsilon_decay

    def update_target(self):
        self.target_model.load_state_dict(self.model.state_dict())
