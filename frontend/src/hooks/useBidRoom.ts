// Custom hook for bid room Socket.IO connection
import { useEffect, useState, useCallback } from 'react';
import { io, Socket } from 'socket.io-client';
import AsyncStorage from '@react-native-async-storage/async-storage';
import { Bid } from '../types';

const SOCKET_URL = process.env.EXPO_PUBLIC_BACKEND_URL || '';

interface BidRoomHook {
  socket: Socket | null;
  connected: boolean;
  remainingSeconds: number;
  bids: Bid[];
  joinRoom: (roomId: string) => void;
  submitBid: (roomId: string, amount: number) => void;
  leaveRoom: () => void;
}

export function useBidRoom(): BidRoomHook {
  const [socket, setSocket] = useState<Socket | null>(null);
  const [connected, setConnected] = useState(false);
  const [remainingSeconds, setRemainingSeconds] = useState(0);
  const [bids, setBids] = useState<Bid[]>([]);

  useEffect(() => {
    const newSocket = io(SOCKET_URL, {
      transports: ['websocket', 'polling'],
      autoConnect: false,
    });

    newSocket.on('connect', () => {
      console.log('Socket connected');
      setConnected(true);
    });

    newSocket.on('disconnect', () => {
      console.log('Socket disconnected');
      setConnected(false);
    });

    newSocket.on('timer_update', (data: { room_id: string; remaining_seconds: number }) => {
      setRemainingSeconds(data.remaining_seconds);
    });

    newSocket.on('bid_update', (data: Bid) => {
      setBids((prev) => {
        const filtered = prev.filter(b => b.contractor_id !== data.contractor_id);
        return [...filtered, data];
      });
    });

    newSocket.on('room_started', (data: { room_id: string; ends_at: string }) => {
      console.log('Room started:', data);
    });

    newSocket.on('room_closed', (data: { room_id: string; bids: Bid[] }) => {
      console.log('Room closed:', data);
      setBids(data.bids);
      setRemainingSeconds(0);
    });

    newSocket.on('contractor_joined', (data: any) => {
      console.log('Contractor joined:', data);
    });

    newSocket.on('bid_error', (data: { message: string }) => {
      console.error('Bid error:', data.message);
      alert(data.message);
    });

    setSocket(newSocket);

    return () => {
      newSocket.close();
    };
  }, []);

  const joinRoom = useCallback(async (roomId: string) => {
    if (!socket) return;

    const token = await AsyncStorage.getItem('auth_token');
    if (!token) {
      console.error('No auth token');
      return;
    }

    socket.connect();
    socket.emit('join_room', { room_id: roomId, token });
  }, [socket]);

  const submitBid = useCallback(async (roomId: string, amount: number) => {
    if (!socket || !connected) {
      console.error('Socket not connected');
      return;
    }

    const token = await AsyncStorage.getItem('auth_token');
    if (!token) {
      console.error('No auth token');
      return;
    }

    socket.emit('submit_bid', { room_id: roomId, amount, token });
  }, [socket, connected]);

  const leaveRoom = useCallback(() => {
    if (socket) {
      socket.disconnect();
    }
  }, [socket]);

  return {
    socket,
    connected,
    remainingSeconds,
    bids,
    joinRoom,
    submitBid,
    leaveRoom,
  };
}
