import torch
import numpy as np
import random
from Reinforcement_Learning.DQN_Agent import DQNAgent


class DDQNAgent(DQNAgent):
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
            next_q_online = self.model(next_states).view(-1, self.num_launchers, self.action_dim).clone()
            next_q_online[~next_masks] = -1e9
            best_next_actions = next_q_online.argmax(dim=2, keepdim=True)

            next_q_target = self.target_model(next_states).view(-1, self.num_launchers, self.action_dim)
            next_q_value = next_q_target.gather(2, best_next_actions).squeeze(2)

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
